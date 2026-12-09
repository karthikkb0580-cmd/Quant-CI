import subprocess

import pytest

from backend.app.intelligence import commit_dependency_graph
from backend.app.intelligence.commit_dependency_graph import (
    DependencyGraphCache,
    build_commit_dependency_graph,
)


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
        "import utility\nimport optional_module\n",
        encoding="utf-8",
    )

    (tmp_path / "utility.py").write_text(
        "VALUE = 10\n",
        encoding="utf-8",
    )

    return tmp_path, commit(tmp_path, "Initial repository")


def test_warm_graph_matches_cold_graph(repository, monkeypatch):
    root, base = repository
    cache = DependencyGraphCache(root)

    cold = build_commit_dependency_graph(root, base, cache=cache)

    def reject_read(*args, **kwargs):
        pytest.fail("Unchanged source should not be read again")

    monkeypatch.setattr(
        commit_dependency_graph,
        "read_blob",
        reject_read,
    )

    warm = build_commit_dependency_graph(root, base, cache=cache)

    assert cold == warm
    assert cache.statistics()["hits"] == 2
    assert cache.statistics()["misses"] == 2


def test_modified_file_is_reanalyzed(repository):
    root, base = repository
    cache = DependencyGraphCache(root)

    build_commit_dependency_graph(root, base, cache=cache)

    (root / "utility.py").write_text(
        "VALUE = 20\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify utility")

    result = build_commit_dependency_graph(root, head, cache=cache)

    assert result == build_commit_dependency_graph(root, head)
    assert cache.statistics()["hits"] == 1
    assert cache.statistics()["misses"] == 3


def test_new_module_changes_existing_import_resolution(repository):
    root, base = repository
    cache = DependencyGraphCache(root)

    previous = build_commit_dependency_graph(root, base, cache=cache)

    assert (
        "service.py",
        "optional_module.py",
    ) not in previous.edges

    (root / "optional_module.py").write_text(
        "VALUE = True\n",
        encoding="utf-8",
    )

    head = commit(root, "Add optional module")

    current = build_commit_dependency_graph(root, head, cache=cache)

    assert (
        "service.py",
        "optional_module.py",
    ) in current.edges

    assert current == build_commit_dependency_graph(root, head)
    assert cache.statistics()["hits"] == 2


def test_deleted_module_removes_dependency_edge(repository):
    root, base = repository
    cache = DependencyGraphCache(root)

    previous = build_commit_dependency_graph(root, base, cache=cache)

    assert ("service.py", "utility.py") in previous.edges

    (root / "utility.py").unlink()

    head = commit(root, "Delete utility")

    current = build_commit_dependency_graph(root, head, cache=cache)

    assert ("service.py", "utility.py") not in current.edges
    assert current == build_commit_dependency_graph(root, head)


def test_rename_recalculates_module_identity(repository):
    root, base = repository
    cache = DependencyGraphCache(root)

    build_commit_dependency_graph(root, base, cache=cache)

    git(root, "mv", "utility.py", "renamed.py")

    head = commit(root, "Rename utility")

    current = build_commit_dependency_graph(root, head, cache=cache)

    assert current == build_commit_dependency_graph(root, head)
    assert "utility.py" not in current.paths
    assert "renamed.py" in current.paths
    assert ("service.py", "utility.py") not in current.edges


def test_failed_parse_is_not_cached(repository):
    root, _base = repository
    cache = DependencyGraphCache(root)

    (root / "broken.py").write_text(
        "def invalid(",
        encoding="utf-8",
    )

    head = commit(root, "Invalid source")

    first = build_commit_dependency_graph(root, head, cache=cache)
    second = build_commit_dependency_graph(root, head, cache=cache)

    assert not first.complete
    assert first == second
    assert cache.statistics()["entries"] == 2
    assert cache.statistics()["hits"] == 2
    assert cache.statistics()["misses"] == 4


def test_cache_preserves_analysis_budget(repository, monkeypatch):
    root, base = repository
    cache = DependencyGraphCache(root)

    build_commit_dependency_graph(root, base, cache=cache)

    monkeypatch.setattr(
        commit_dependency_graph,
        "MAX_GRAPH_SOURCE_BYTES",
        1,
    )

    cached = build_commit_dependency_graph(root, base, cache=cache)
    uncached = build_commit_dependency_graph(root, base)

    assert not cached.complete
    assert cached == uncached


def test_cache_capacity_is_bounded(repository):
    root, base = repository
    cache = DependencyGraphCache(root, max_entries=1)

    first = build_commit_dependency_graph(root, base, cache=cache)
    second = build_commit_dependency_graph(root, base, cache=cache)

    assert first == second
    assert cache.statistics()["entries"] == 1
    assert cache.statistics()["misses"] == 4


def test_repository_mismatch_rejected(repository):
    root, base = repository
    cache = DependencyGraphCache(root)

    other = root / "other"
    other.mkdir()

    with pytest.raises(ValueError, match="repository mismatch"):
        build_commit_dependency_graph(other, base, cache=cache)


def test_analyzer_version_invalidates_cache(repository, monkeypatch):
    root, base = repository
    cache = DependencyGraphCache(root)

    build_commit_dependency_graph(root, base, cache=cache)

    monkeypatch.setattr(
        commit_dependency_graph,
        "GRAPH_VERSION",
        "quantci-graph-test-version",
    )

    result = build_commit_dependency_graph(root, base, cache=cache)

    assert result.analyzer_version == "quantci-graph-test-version"
    assert cache.statistics()["hits"] == 0
    assert cache.statistics()["misses"] == 4
