import subprocess

import pytest

from backend.app.intelligence.commit_dependency_graph import (
    GRAPH_VERSION,
    CachedImportEvidence,
    build_commit_dependency_graph,
)
from backend.app.intelligence.persistent_dependency_cache import (
    PersistentDependencyGraphCache,
    decode_import_entry,
)

SECRET = b"a" * 32


def git(root, *arguments):
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout.strip()


def commit(root, message):
    git(root, "add", "--all")
    git(root, "commit", "--no-gpg-sign", "-m", message)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path):
    git(tmp_path, "init")
    git(tmp_path, "config", "user.name", "QuantCI Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")

    (tmp_path / "service.py").write_text(
        "import utility\n",
        encoding="utf-8",
    )

    (tmp_path / "utility.py").write_text(
        "VALUE = 1\n",
        encoding="utf-8",
    )

    base = commit(tmp_path, "Initial repository")

    return tmp_path, base


def create_cache(root, secret=SECRET, max_entries=2048):
    return PersistentDependencyGraphCache(
        root,
        root / ".git" / "dependency.cache",
        secret,
        max_entries=max_entries,
    )


def test_graph_roundtrip(repository):
    root, base = repository

    first = create_cache(root)
    expected = build_commit_dependency_graph(root, base, cache=first)

    assert first.flush()

    second = create_cache(root)
    actual = build_commit_dependency_graph(root, base, cache=second)

    assert actual == expected
    assert second.statistics()["persistent_hits"] == 2
    assert second.statistics()["misses"] == 0
    assert ("service.py", "utility.py") in actual.edges


def test_graph_avoids_reparsing(repository, monkeypatch):
    root, base = repository

    first = create_cache(root)
    expected = build_commit_dependency_graph(root, base, cache=first)

    assert first.flush()

    def forbidden(*args, **kwargs):
        raise AssertionError("Cached dependency source parsed again")

    monkeypatch.setattr(
        "backend.app.intelligence.commit_dependency_graph.parse_source",
        forbidden,
    )

    second = create_cache(root)

    assert (
        build_commit_dependency_graph(
            root,
            base,
            cache=second,
        )
        == expected
    )

    assert second.statistics()["persistent_hits"] == 2


def test_changed_blob_invalidates_entry(repository):
    root, base = repository

    first = create_cache(root)
    build_commit_dependency_graph(root, base, cache=first)

    assert first.flush()

    (root / "service.py").write_text(
        "import os\n",
        encoding="utf-8",
    )

    head = commit(root, "Change dependency")

    second = create_cache(root)
    actual = build_commit_dependency_graph(root, head, cache=second)

    assert actual == build_commit_dependency_graph(root, head)
    assert second.statistics()["persistent_hits"] == 1
    assert second.statistics()["misses"] == 1


def test_deleted_module_rebuilds_graph(repository):
    root, base = repository

    first = create_cache(root)
    build_commit_dependency_graph(root, base, cache=first)

    assert first.flush()

    (root / "utility.py").unlink()

    head = commit(root, "Remove dependency")

    second = create_cache(root)
    actual = build_commit_dependency_graph(root, head, cache=second)

    assert actual == build_commit_dependency_graph(root, head)
    assert actual.edges == ()
    assert second.statistics()["persistent_hits"] == 1


def test_corrupted_graph_cache(repository):
    root, base = repository

    first = create_cache(root)
    expected = build_commit_dependency_graph(root, base, cache=first)

    assert first.flush()

    first.store.path.write_bytes(b"invalid-cache")

    second = create_cache(root)

    assert (
        build_commit_dependency_graph(
            root,
            base,
            cache=second,
        )
        == expected
    )

    assert second.statistics()["persistent_hits"] == 0


def test_graph_wrong_secret(repository):
    root, base = repository

    first = create_cache(root)
    expected = build_commit_dependency_graph(root, base, cache=first)

    assert first.flush()

    second = create_cache(root, secret=b"b" * 32)

    assert (
        build_commit_dependency_graph(
            root,
            base,
            cache=second,
        )
        == expected
    )

    assert second.statistics()["persistent_hits"] == 0


def test_graph_invalid_typed_entry(repository):
    root, base = repository

    first = create_cache(root)

    blob = git(root, "rev-parse", f"{base}:service.py")

    key = (
        GRAPH_VERSION,
        "service.py",
        blob,
        "100644",
        "service",
        False,
    )

    first.store.save(
        {
            first.store.make_key(*key): {
                "source_size": -1,
                "imports": ["utility"],
            },
        }
    )

    second = create_cache(root)

    assert build_commit_dependency_graph(
        root,
        base,
        cache=second,
    ) == build_commit_dependency_graph(root, base)

    assert second.statistics()["invalid_entries"] == 1


def test_graph_preserves_source_budget(repository, monkeypatch):
    root, base = repository

    first = create_cache(root)
    build_commit_dependency_graph(root, base, cache=first)

    assert first.flush()

    monkeypatch.setattr(
        "backend.app.intelligence.commit_dependency_graph.MAX_GRAPH_SOURCE_BYTES",
        1,
    )

    second = create_cache(root)

    actual = build_commit_dependency_graph(root, base, cache=second)
    expected = build_commit_dependency_graph(root, base)

    assert actual == expected
    assert not actual.complete


def test_graph_cache_capacity(repository):
    root, base = repository

    cache = create_cache(root, max_entries=1)

    build_commit_dependency_graph(root, base, cache=cache)

    assert cache.statistics()["entries"] == 1
    assert cache.flush()


def test_valid_empty_imports():
    assert decode_import_entry(
        {
            "source_size": 10,
            "imports": [],
        }
    ) == CachedImportEvidence(
        source_size=10,
        imports=(),
    )


@pytest.mark.parametrize(
    "record",
    [
        None,
        [],
        {},
        {"source_size": -1, "imports": []},
        {"source_size": True, "imports": []},
        {"source_size": 10, "imports": [123]},
        {"source_size": 10, "imports": [""]},
        {"source_size": 10, "imports": ["../file"]},
        {"source_size": 10, "imports": ["a", "a"]},
        {"source_size": 10, "imports": ["z", "a"]},
        {"source_size": 10, "imports": ["a" * 8193]},
    ],
)
def test_invalid_import_entries(record):
    assert decode_import_entry(record) is None


@pytest.mark.parametrize(
    "index,value",
    [
        (0, "future-version"),
        (1, "other/service.py"),
        (2, "b" * 40),
        (3, "100755"),
        (4, "other.service"),
        (5, True),
    ],
)
def test_graph_key_context_invalidation(
    repository,
    index,
    value,
):
    root, _ = repository

    first = create_cache(root)

    key = (
        GRAPH_VERSION,
        "service.py",
        "a" * 40,
        "100644",
        "service",
        False,
    )

    first.remember(
        key,
        CachedImportEvidence(
            source_size=10,
            imports=("utility",),
        ),
    )

    assert first.flush()

    second = create_cache(root)

    modified = list(key)
    modified[index] = value

    assert second.lookup(tuple(modified)) is None
    assert second.lookup(key) is not None
