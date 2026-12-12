import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

SHA_PATTERN = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
MAX_CHANGED_FILES = 5000
MAX_DIFF_BYTES = 8_000_000
GIT_TIMEOUT = 30

CHANGE_TYPES = {
    "A": "added",
    "M": "modified",
    "D": "deleted",
    "R": "renamed",
    "T": "type_changed",
}


class CommitDiffError(ValueError):
    pass


@dataclass(frozen=True)
class ChangedFile:
    path: str
    change_type: str
    previous_path: str | None
    previous_blob: str
    current_blob: str
    previous_mode: str
    current_mode: str


@dataclass(frozen=True)
class CommitDiff:
    base_sha: str
    head_sha: str
    changed_files: tuple[ChangedFile, ...]


def run_git(root: Path, *arguments: str) -> bytes:
    try:
        result = subprocess.run(
            [
                "git",
                "--no-replace-objects",
                "-C",
                str(root),
                *arguments,
            ],
            capture_output=True,
            check=True,
            timeout=GIT_TIMEOUT,
        )
    except (
        OSError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
    ):
        raise CommitDiffError("Git acquisition failed") from None

    if len(result.stdout) > MAX_DIFF_BYTES:
        raise CommitDiffError("Git output exceeds analysis limit")

    return result.stdout


def verify_commit(root: Path, sha: str) -> str:
    if not SHA_PATTERN.fullmatch(sha):
        raise CommitDiffError("A full commit SHA is required")

    resolved = (
        run_git(
            root,
            "rev-parse",
            "--verify",
            f"{sha}^{{commit}}",
        )
        .decode("ascii")
        .strip()
    )

    if resolved != sha:
        raise CommitDiffError("Commit identity mismatch")

    return resolved


def validate_path(value: str) -> str:
    parts = value.split("/")

    if (
        not value
        or "\\" in value
        or ":" in value
        or any(part in {"", ".", ".."} for part in parts)
    ):
        raise CommitDiffError("Unsupported repository path")

    return value


def parse_raw_diff(raw: bytes) -> tuple[ChangedFile, ...]:
    if not raw:
        return ()

    if not raw.endswith(b"\x00"):
        raise CommitDiffError("Incomplete Git diff output")

    try:
        records = raw[:-1].decode("utf-8").split("\x00")
    except UnicodeDecodeError:
        raise CommitDiffError("Unsupported path encoding") from None

    changes = []
    index = 0

    while index < len(records):
        if len(changes) >= MAX_CHANGED_FILES:
            raise CommitDiffError("Changed file limit exceeded")

        header = records[index].split()
        index += 1

        if len(header) != 5 or not header[0].startswith(":"):
            raise CommitDiffError("Invalid Git diff metadata")

        old_mode = header[0][1:]
        new_mode, old_blob, new_blob, status = header[1:]

        if not all(re.fullmatch(r"[0-7]{6}", mode) for mode in (old_mode, new_mode)):
            raise CommitDiffError("Invalid Git file mode")

        if not all(SHA_PATTERN.fullmatch(blob) for blob in (old_blob, new_blob)):
            raise CommitDiffError("Invalid Git blob identity")

        if not status:
            raise CommitDiffError("Missing change status")

        kind = status[0]

        if kind not in CHANGE_TYPES:
            raise CommitDiffError("Unsupported Git change type")

        if index >= len(records):
            raise CommitDiffError("Missing changed file path")

        first_path = validate_path(records[index])
        index += 1
        previous_path = None
        current_path = first_path

        if kind == "R":
            if index >= len(records):
                raise CommitDiffError("Missing renamed file path")

            previous_path = first_path
            current_path = validate_path(records[index])
            index += 1

        changes.append(
            ChangedFile(
                path=current_path,
                change_type=CHANGE_TYPES[kind],
                previous_path=previous_path,
                previous_blob=old_blob,
                current_blob=new_blob,
                previous_mode=old_mode,
                current_mode=new_mode,
            )
        )

    return tuple(changes)


def acquire_commit_diff(
    root: Path,
    base_sha: str,
    head_sha: str,
) -> CommitDiff:
    root = Path(root).resolve()

    if not root.is_dir():
        raise CommitDiffError("Repository directory unavailable")

    base = verify_commit(root, base_sha)
    head = verify_commit(root, head_sha)

    raw = run_git(
        root,
        "diff",
        "--raw",
        "-z",
        "--no-abbrev",
        "--no-ext-diff",
        "--no-textconv",
        "--no-relative",
        "--ignore-submodules=none",
        "--find-renames",
        "-l1000",
        base,
        head,
        "--",
    )

    return CommitDiff(
        base_sha=base,
        head_sha=head,
        changed_files=parse_raw_diff(raw),
    )
