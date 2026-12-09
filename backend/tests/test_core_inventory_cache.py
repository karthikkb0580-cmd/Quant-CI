import subprocess

import pytest

from backend.app.intelligence import core_discovery
from backend.app.intelligence.core_discovery import (
    CoreInventoryCache,
    discover_core,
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

    (tmp_path / "auth.py").write_text(
        "def authenticate(user): return user is not None\n",
        encoding="utf-8",
    )

    (tmp_path / "formatter.py").write_text(
        "def format_text(value): return str(value)\n",
        encoding="utf-8",
    )

    return tmp_path, commit(tmp_path, "Initial repository")


def test_warm_cache_matches_cold_inventory(repository, monkeypatch):
    root, base = repository
    cache = CoreInventoryCache(root)

    cold = discover_core(root, base, cache=cache)

    def reject_read(*args, **kwargs):
        pytest.fail("Unchanged source should not be read again")

    monkeypatch.setattr(core_discovery, "read_blob", reject_read)

    warm = discover_core(root, base, cache=cache)

    assert warm == cold
    assert cache.statistics()["hits"] == 2
    assert cache.statistics()["misses"] == 2


def test_only_modified_file_requires_new_analysis(repository):
    root, base = repository
    cache = CoreInventoryCache(root)

    discover_core(root, base, cache=cache)

    (root / "formatter.py").write_text(
        "def format_text(value): return repr(value)\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify formatter")

    result = discover_core(root, head, cache=cache)

    assert result == discover_core(root, head)
    assert cache.statistics()["hits"] == 1
    assert cache.statistics()["misses"] == 3


def test_rename_rechecks_path_evidence(repository):
    root, base = repository
    cache = CoreInventoryCache(root)

    discover_core(root, base, cache=cache)

    git(root, "mv", "formatter.py", "security.py")

    head = commit(root, "Rename formatter")

    result = discover_core(root, head, cache=cache)

    assert result == discover_core(root, head)

    candidates = {item.path for item in result.candidates}

    assert "security.py" in candidates
    assert "formatter.py" not in candidates
    assert cache.statistics()["misses"] == 3


def test_failed_analysis_not_cached(repository):
    root, _base = repository
    cache = CoreInventoryCache(root)

    (root / "broken.py").write_text(
        "def invalid(",
        encoding="utf-8",
    )

    head = commit(root, "Invalid source")

    first = discover_core(root, head, cache=cache)
    second = discover_core(root, head, cache=cache)

    assert not first.python_scan_complete
    assert second == first
    assert cache.statistics()["entries"] == 2
    assert cache.statistics()["hits"] == 2
    assert cache.statistics()["misses"] == 4


def test_cached_inventory_respects_source_budget(
    repository,
    monkeypatch,
):
    root, base = repository
    cache = CoreInventoryCache(root)

    discover_core(root, base, cache=cache)

    monkeypatch.setattr(core_discovery, "MAX_SCAN_BYTES", 1)

    cached = discover_core(root, base, cache=cache)
    uncached = discover_core(root, base)

    assert not cached.python_scan_complete
    assert cached == uncached


def test_cache_capacity_is_bounded(repository):
    root, base = repository
    cache = CoreInventoryCache(root, max_entries=1)

    first = discover_core(root, base, cache=cache)
    second = discover_core(root, base, cache=cache)

    assert first == second
    assert cache.statistics()["entries"] == 1
    assert cache.statistics()["misses"] == 4


def test_cache_repository_mismatch_rejected(repository):
    root, base = repository
    cache = CoreInventoryCache(root)

    other = root / "other"
    other.mkdir()

    with pytest.raises(ValueError, match="repository mismatch"):
        discover_core(other, base, cache=cache)


def test_analyzer_version_invalidates_entries(
    repository,
    monkeypatch,
):
    root, base = repository
    cache = CoreInventoryCache(root)

    discover_core(root, base, cache=cache)

    monkeypatch.setattr(
        core_discovery,
        "CORE_DISCOVERY_VERSION",
        "quantci-core-test-version",
    )

    result = discover_core(root, base, cache=cache)

    assert result.analyzer_version == "quantci-core-test-version"
    assert cache.statistics()["hits"] == 0
    assert cache.statistics()["misses"] == 4
