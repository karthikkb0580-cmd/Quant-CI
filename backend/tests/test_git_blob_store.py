import subprocess
import sys

import pytest

from backend.app.intelligence.commit_diff import CommitDiffError
from backend.app.intelligence.commit_semantics import read_blob
from backend.app.intelligence.git_blob_store import GitBlobStore
from backend.app.intelligence.semantic_diff import MAX_SOURCE_BYTES


def git(root, *args, data=None):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        input=data,
        capture_output=True,
        check=True,
    ).stdout


@pytest.fixture
def repository(tmp_path):
    root = tmp_path / "repository"
    root.mkdir()

    git(root, "init")
    git(root, "config", "user.name", "QuantCI Test")
    git(root, "config", "user.email", "quantci@example.test")

    return root


def write_blob(root, content):
    return (
        git(
            root,
            "hash-object",
            "-w",
            "--stdin",
            data=content,
        )
        .decode("ascii")
        .strip()
    )


def test_batch_matches_legacy(repository):
    content = b"def calculate():\n    return 42\n"
    identity = write_blob(repository, content)

    store = GitBlobStore(repository)
    store.prefetch([identity])

    original = read_blob(
        repository,
        identity,
        "100644",
        MAX_SOURCE_BYTES,
    )

    cached = read_blob(
        repository,
        identity,
        "100644",
        MAX_SOURCE_BYTES,
        blob_store=store,
    )

    assert original == cached == content
    assert store.statistics()["hits"] == 1


def test_multiple_objects(repository):
    contents = [b"first", b"second", b"third"]

    identities = [write_blob(repository, content) for content in contents]

    store = GitBlobStore(repository)
    store.prefetch(identities)

    assert store.statistics()["entries"] == 3
    assert store.statistics()["batch_calls"] == 2

    for identity, content in zip(identities, contents, strict=True):
        assert store.get(repository, identity) == content


def test_duplicate_requests(repository):
    identity = write_blob(repository, b"duplicate")

    store = GitBlobStore(repository)
    store.prefetch([identity, identity, identity])

    assert store.statistics()["entries"] == 1
    assert store.statistics()["content_requests"] == 1

    store.prefetch([identity])

    assert store.statistics()["batch_calls"] == 2


def test_empty_blob(repository):
    identity = write_blob(repository, b"")

    store = GitBlobStore(repository)
    store.prefetch([identity])

    assert store.get(repository, identity) == b""


def test_binary_blob(repository):
    content = b"\x00\xff\nbinary\r\ncontent\x00"

    identity = write_blob(repository, content)

    store = GitBlobStore(repository)
    store.prefetch([identity])

    assert store.get(repository, identity) == content


def test_invalid_identity(repository):
    store = GitBlobStore(repository)

    with pytest.raises(CommitDiffError):
        store.prefetch(["invalid"])


def test_missing_object(repository):
    store = GitBlobStore(repository)

    identity = "1" * 40

    store.prefetch([identity])

    assert store.get(repository, identity) is None


def test_oversized_blob(repository):
    identity = write_blob(
        repository,
        b"x" * (MAX_SOURCE_BYTES + 1),
    )

    store = GitBlobStore(repository)
    store.prefetch([identity])

    assert store.get(repository, identity) is None


def test_cached_blob_preserves_budget(repository):
    identity = write_blob(repository, b"123456789")

    store = GitBlobStore(repository)
    store.prefetch([identity])

    with pytest.raises(CommitDiffError):
        read_blob(
            repository,
            identity,
            "100644",
            3,
            blob_store=store,
        )


def test_unsupported_file_mode(repository):
    identity = write_blob(repository, b"content")

    store = GitBlobStore(repository)
    store.prefetch([identity])

    with pytest.raises(CommitDiffError):
        read_blob(
            repository,
            identity,
            "120000",
            MAX_SOURCE_BYTES,
            blob_store=store,
        )


def test_repository_isolation(repository, tmp_path):
    identity = write_blob(repository, b"content")

    store = GitBlobStore(repository)
    store.prefetch([identity])

    other = tmp_path / "other"
    other.mkdir()

    with pytest.raises(CommitDiffError):
        store.get(other, identity)


def test_non_blob_object(repository):
    (repository / "example.py").write_text(
        "value = 1\n",
        encoding="utf-8",
    )

    git(repository, "add", ".")
    git(repository, "commit", "-m", "initial")

    commit = (
        git(
            repository,
            "rev-parse",
            "HEAD",
        )
        .decode("ascii")
        .strip()
    )

    store = GitBlobStore(repository)
    store.prefetch([commit])

    assert store.get(repository, commit) is None


def test_malformed_metadata(repository, monkeypatch):
    identity = write_blob(repository, b"content")

    store = GitBlobStore(repository)

    monkeypatch.setattr(
        store,
        "_run_batch",
        lambda *args: b"invalid metadata\n",
    )

    with pytest.raises(CommitDiffError):
        store.prefetch([identity])


def test_truncated_content(repository, monkeypatch):
    identity = write_blob(repository, b"content")

    store = GitBlobStore(repository)

    original = store._run_batch

    def truncated(argument, identities, output_limit):
        result = original(argument, identities, output_limit)

        if argument == "--batch":
            return result[:-2]

        return result

    monkeypatch.setattr(store, "_run_batch", truncated)

    with pytest.raises(CommitDiffError):
        store.prefetch([identity])

    assert store.statistics()["entries"] == 0


def test_timeout(repository, monkeypatch):
    identity = write_blob(repository, b"content")

    store = GitBlobStore(repository)

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("git", 30)

    monkeypatch.setattr(subprocess, "Popen", timeout)

    with pytest.raises(CommitDiffError):
        store.prefetch([identity])


def test_commit_snapshot_prefetch(repository):
    source = repository / "example.py"

    source.write_text("value = 1\n", encoding="utf-8")

    git(repository, "add", ".")
    git(repository, "commit", "-m", "base")

    base = (
        git(
            repository,
            "rev-parse",
            "HEAD",
        )
        .decode("ascii")
        .strip()
    )

    source.write_text("value = 2\n", encoding="utf-8")

    git(repository, "add", ".")
    git(repository, "commit", "-m", "head")

    head = (
        git(
            repository,
            "rev-parse",
            "HEAD",
        )
        .decode("ascii")
        .strip()
    )

    store = GitBlobStore(repository)
    store.prefetch_commits(base, head)

    assert store.statistics()["entries"] == 2


def test_store_byte_limit(repository, monkeypatch):
    from backend.app.intelligence import git_blob_store

    identity = write_blob(repository, b"123456789")

    monkeypatch.setattr(git_blob_store, "MAX_STORE_BYTES", 3)

    store = GitBlobStore(repository)
    store.prefetch([identity])

    assert store.statistics()["entries"] == 0
    assert store.statistics()["bytes"] == 0


@pytest.mark.parametrize("capacity", [1, 2000])
def test_checkout_impact_parity(repository, monkeypatch, capacity):
    from backend.app.intelligence import git_blob_store
    from integrations.quantci_ci.core_impact import analyze_checkout

    monkeypatch.setattr(git_blob_store, "MAX_STORE_OBJECTS", capacity)
    source = repository / "service.py"

    source.write_text(
        "def calculate():\n    return 1\n",
        encoding="utf-8",
    )

    git(repository, "add", ".")
    git(repository, "commit", "-m", "base")

    base = (
        git(
            repository,
            "rev-parse",
            "HEAD",
        )
        .decode("ascii")
        .strip()
    )

    source.write_text(
        "def calculate():\n    return 2\n",
        encoding="utf-8",
    )

    git(repository, "add", ".")
    git(repository, "commit", "-m", "head")

    head = (
        git(
            repository,
            "rev-parse",
            "HEAD",
        )
        .decode("ascii")
        .strip()
    )

    batched = analyze_checkout(repository, base, head)

    monkeypatch.setattr(
        GitBlobStore,
        "prefetch_commits",
        lambda *args: None,
    )

    legacy = analyze_checkout(repository, base, head)

    assert batched == legacy


def test_sha256_batch_framing(tmp_path):
    git(tmp_path, "init", "--object-format=sha256")
    content = b"new\nline\x00"
    sha = write_blob(tmp_path, content)
    assert len(sha) == 64
    store = GitBlobStore(tmp_path)
    store.prefetch([sha])
    assert store.get(tmp_path, sha) == content


def test_metadata_requires_final_newline(repository, monkeypatch):
    store = GitBlobStore(repository)
    identity = "a" * 40
    monkeypatch.setattr(
        store, "_run_batch", lambda *args: f"{identity} blob 0".encode()
    )
    with pytest.raises(CommitDiffError, match="Incomplete"):
        store.prefetch([identity])


def test_batch_rejects_output_over_limit(repository):
    identity = write_blob(repository, b"payload")
    store = GitBlobStore(repository)
    with pytest.raises(CommitDiffError, match="output limit"):
        store._run_batch("--batch", [identity], 3)
    assert store.statistics()["entries"] == 0


def test_batch_deadline_reaps_child(repository, monkeypatch):
    from backend.app.intelligence import git_blob_store

    children = []
    spawn = subprocess.Popen

    def stalled_git(command, **kwargs):
        child = spawn([sys.executable, "-c", "import time; time.sleep(30)"], **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(subprocess, "Popen", stalled_git)
    monkeypatch.setattr(git_blob_store, "GIT_TIMEOUT", 0.1)
    with pytest.raises(CommitDiffError):
        GitBlobStore(repository).prefetch(["a" * 40])
    assert children[0].returncode is not None


def test_snapshot_prefetch_skips_excluded_directories(repository):
    (repository / "build").mkdir()
    (repository / "build" / "generated.py").write_text("x = 1\n")
    git(repository, "add", "-f", "build/generated.py")
    git(repository, "commit", "-m", "Generated source")
    sha = git(repository, "rev-parse", "HEAD").decode().strip()
    store = GitBlobStore(repository)
    store.prefetch_commits(sha, sha)
    assert store.content_requests == 0
    blob = git(repository, "rev-parse", "HEAD:build/generated.py").decode().strip()
    assert (
        read_blob(repository, blob, "100644", 32, blob_store=store).strip() == b"x = 1"
    )


def test_full_store_avoids_metadata_reads_and_preserves_fallback(
    repository, monkeypatch
):
    from backend.app.intelligence import git_blob_store

    monkeypatch.setattr(git_blob_store, "MAX_STORE_OBJECTS", 1)
    first = write_blob(repository, b"first")
    second = write_blob(repository, b"second")
    store = GitBlobStore(repository)
    store.prefetch([first])
    store.prefetch([second])
    assert store.batch_calls == 2
    assert read_blob(repository, second, "100644", 6, blob_store=store) == b"second"
    with pytest.raises(CommitDiffError):
        read_blob(repository, second, "100644", 5, blob_store=store)
