import subprocess
import tempfile
from itertools import islice
from pathlib import Path
from threading import Timer

from backend.app.intelligence.commit_diff import (
    GIT_TIMEOUT,
    SHA_PATTERN,
    CommitDiffError,
    run_git,
    validate_path,
    verify_commit,
)
from backend.app.intelligence.module_graph import EXCLUDED
from backend.app.intelligence.semantic_diff import MAX_SOURCE_BYTES

MAX_BATCH_OBJECTS = 128
MAX_BATCH_BYTES = 4_000_000
MAX_STORE_BYTES = 32_000_000
MAX_STORE_OBJECTS = 2000
MAX_SNAPSHOT_OBJECTS = 1000


class GitBlobStore:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.entries = {}
        self.total_bytes = 0
        self.hits = 0
        self.misses = 0
        self.batch_calls = 0
        self.content_requests = 0

    def _run_batch(self, argument, identities, output_limit):
        if not identities:
            return b""

        if len(identities) > MAX_BATCH_OBJECTS:
            raise CommitDiffError("Git batch object limit exceeded")

        if any(not SHA_PATTERN.fullmatch(sha) for sha in identities):
            raise CommitDiffError("Invalid blob identity")

        payload = ("\n".join(identities) + "\n").encode("ascii")

        self.batch_calls += 1

        try:
            with tempfile.TemporaryFile() as request:
                request.write(payload)
                request.seek(0)
                with subprocess.Popen(
                    [
                        "git",
                        "--no-replace-objects",
                        "-C",
                        str(self.root),
                        "cat-file",
                        argument,
                    ],
                    stdin=request,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                ) as process:
                    deadline = Timer(GIT_TIMEOUT, process.kill)
                    deadline.start()
                    try:
                        result = process.stdout.read(output_limit + 1)
                        if len(result) > output_limit:
                            raise CommitDiffError("Git batch output limit exceeded")
                        if process.wait() != 0:
                            raise CommitDiffError("Git batch acquisition failed")
                    finally:
                        deadline.cancel()
                        if process.poll() is None:
                            process.kill()
                        deadline.join()

        except (
            OSError,
            subprocess.CalledProcessError,
            subprocess.TimeoutExpired,
        ):
            raise CommitDiffError("Git batch acquisition failed") from None

        return result

    def _metadata(self, identities):
        raw = self._run_batch(
            "--batch-check",
            identities,
            len(identities) * 160,
        )

        if not raw.endswith(b"\n"):
            raise CommitDiffError("Incomplete Git batch metadata")
        records = raw[:-1].split(b"\n")

        if len(records) != len(identities):
            raise CommitDiffError("Incomplete Git batch metadata")

        metadata = {}

        for expected, record in zip(identities, records, strict=True):
            parts = record.split(b" ")
            expected_bytes = expected.encode("ascii")

            if parts == [expected_bytes, b"missing"]:
                continue

            if len(parts) != 3 or parts[0] != expected_bytes:
                raise CommitDiffError("Invalid Git batch metadata")

            if not parts[2].isdigit():
                raise CommitDiffError("Invalid Git object size")

            size = int(parts[2])

            if parts[1] != b"blob":
                continue

            if size > MAX_SOURCE_BYTES:
                continue

            metadata[expected] = size

        return metadata

    def _acquire(self, metadata):
        if not metadata:
            return

        identities = list(metadata)
        expected_bytes = sum(metadata.values())

        if expected_bytes > MAX_BATCH_BYTES:
            raise CommitDiffError("Git batch source limit exceeded")

        if self.total_bytes + expected_bytes > MAX_STORE_BYTES:
            raise CommitDiffError("Git blob store byte limit exceeded")

        if len(self.entries) + len(identities) > MAX_STORE_OBJECTS:
            raise CommitDiffError("Git blob store object limit exceeded")

        raw = self._run_batch(
            "--batch",
            identities,
            expected_bytes + len(identities) * 160,
        )

        position = 0
        acquired = {}

        for identity in identities:
            header_end = raw.find(b"\n", position, position + 160)

            if header_end == -1:
                raise CommitDiffError("Incomplete Git blob header")

            size = metadata[identity]
            expected_header = f"{identity} blob {size}".encode("ascii")

            if raw[position:header_end] != expected_header:
                raise CommitDiffError("Git blob metadata mismatch")

            start = header_end + 1
            end = start + size

            if end >= len(raw) or raw[end : end + 1] != b"\n":
                raise CommitDiffError("Incomplete Git blob content")

            content = raw[start:end]

            if len(content) != size:
                raise CommitDiffError("Git blob size mismatch")

            acquired[identity] = content
            position = end + 1

        if position != len(raw):
            raise CommitDiffError("Unexpected Git batch content")

        self.entries.update(acquired)
        self.total_bytes += expected_bytes
        self.content_requests += len(acquired)

    def prefetch(self, identities):
        if len(self.entries) >= MAX_STORE_OBJECTS:
            return
        requested = {}
        for identity in islice(identities, MAX_STORE_OBJECTS):
            if not SHA_PATTERN.fullmatch(identity):
                raise CommitDiffError("Invalid blob identity")

            if identity not in self.entries:
                requested[identity] = None

        pending = list(requested)

        for offset in range(0, len(pending), MAX_BATCH_OBJECTS):
            group = pending[offset : offset + MAX_BATCH_OBJECTS]
            metadata = self._metadata(group)

            batch = {}
            batch_bytes = 0

            for identity, size in metadata.items():
                if batch_bytes + size > MAX_BATCH_BYTES:
                    self._acquire(batch)
                    batch = {}
                    batch_bytes = 0

                if self.total_bytes + batch_bytes + size > MAX_STORE_BYTES:
                    continue

                if len(self.entries) + len(batch) >= MAX_STORE_OBJECTS:
                    break

                batch[identity] = size
                batch_bytes += size

            self._acquire(batch)

            if len(self.entries) >= MAX_STORE_OBJECTS:
                break

    def snapshot_blobs(self, commit_sha):
        sha = verify_commit(self.root, commit_sha)

        raw = run_git(
            self.root,
            "ls-tree",
            "-r",
            "-z",
            "--full-tree",
            sha,
        )

        if raw and not raw.endswith(b"\x00"):
            raise CommitDiffError("Incomplete Git tree")

        identities = {}

        for record in raw.split(b"\x00"):
            if not record:
                continue

            try:
                metadata, path = record.split(b"\t", 1)
                mode, kind, blob = metadata.decode("ascii").split()
            except ValueError, UnicodeError:
                continue

            if not path.endswith(b".py"):
                continue

            try:
                name = validate_path(path.decode("utf-8"))
            except ValueError, UnicodeError:
                continue
            if any(directory in EXCLUDED for directory in name.split("/")[:-1]):
                continue

            if kind != "blob" or mode not in {"100644", "100755"}:
                continue

            if not SHA_PATTERN.fullmatch(blob):
                continue

            identities[blob] = None

            if len(identities) >= MAX_SNAPSHOT_OBJECTS:
                break

        return tuple(identities)

    def prefetch_commits(self, base_sha, head_sha):
        identities = dict.fromkeys(
            self.snapshot_blobs(base_sha) + self.snapshot_blobs(head_sha)
        )

        self.prefetch(identities)

    def get(self, root, identity):
        if Path(root).resolve() != self.root:
            raise CommitDiffError("Git blob store repository mismatch")

        if identity not in self.entries:
            self.misses += 1
            return None

        self.hits += 1

        return self.entries[identity]

    def statistics(self):
        return {
            "entries": len(self.entries),
            "bytes": self.total_bytes,
            "hits": self.hits,
            "misses": self.misses,
            "batch_calls": self.batch_calls,
            "content_requests": self.content_requests,
            "max_bytes": MAX_STORE_BYTES,
            "max_objects": MAX_STORE_OBJECTS,
        }
