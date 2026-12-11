import subprocess

import pytest

from backend.app.intelligence.change_classifier import classify_commit
from backend.app.intelligence.commit_semantics import analyze_commit_semantics
from backend.app.intelligence.core_discovery import (
    assess_direct_core_impact,
    discover_core,
    inspect_python,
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
        "def authenticate(user):\n    return user is not None\n",
        encoding="utf-8",
    )

    (tmp_path / "formatter.py").write_text(
        "def format_text(value):\n    return str(value)\n",
        encoding="utf-8",
    )

    base = commit(tmp_path, "Initial repository")

    return tmp_path, base


def test_api_route():
    result = inspect_python(
        "service.py",
        '@router.get("/users")\ndef users(): return []',
    )

    assert any(
        item.kind == "api_entry_point" and item.symbol == "users" for item in result
    )


def test_security_function():
    result = inspect_python(
        "service.py",
        "def verify_token(token): return token",
    )

    assert any(item.kind == "security_function" for item in result)


def test_database_operation():
    result = inspect_python(
        "service.py",
        "def save(session): session.commit()",
    )

    assert any(item.kind == "database_operation" for item in result)


def test_application_constructor():
    result = inspect_python(
        "service.py",
        "app = FastAPI()",
    )

    assert any(item.kind == "application_constructor" for item in result)


def test_main_entry_point():
    result = inspect_python(
        "service.py",
        'if __name__ == "__main__": run()',
    )

    assert any(item.kind == "main_entry_point" for item in result)


def test_no_candidate_is_not_proof_of_safety():
    result = inspect_python(
        "formatter.py",
        "def format_text(value): return str(value)",
    )

    assert result == ()


def test_repository_core_inventory(repository):
    root, base = repository

    result = discover_core(root, base)

    assert result.python_scan_complete
    assert result.scanned_files == 2

    assert {item.path for item in result.candidates} == {"auth.py"}


def test_immutable_commit_snapshot(repository):
    root, base = repository

    (root / "auth.py").unlink()

    result = discover_core(root, base)

    assert any(item.path == "auth.py" for item in result.candidates)


def test_direct_core_modification(repository):
    root, base = repository

    (root / "auth.py").write_text(
        "def authenticate(user):\n    return True\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify authentication")

    classification = classify_commit(analyze_commit_semantics(root, base, head))

    impact = assess_direct_core_impact(
        classification,
        discover_core(root, base),
        discover_core(root, head),
    )

    assert impact.state == "candidate_detected"
    assert impact.affected_paths == ("auth.py",)


def test_deleted_core_file(repository):
    root, base = repository

    (root / "auth.py").unlink()

    head = commit(root, "Delete authentication")

    classification = classify_commit(analyze_commit_semantics(root, base, head))

    impact = assess_direct_core_impact(
        classification,
        discover_core(root, base),
        discover_core(root, head),
    )

    assert impact.state == "candidate_detected"
    assert "auth.py" in impact.affected_paths


def test_renamed_core_file(repository):
    root, base = repository

    git(root, "mv", "auth.py", "service.py")

    head = commit(root, "Rename authentication")

    classification = classify_commit(analyze_commit_semantics(root, base, head))

    impact = assess_direct_core_impact(
        classification,
        discover_core(root, base),
        discover_core(root, head),
    )

    assert impact.state == "candidate_detected"
    assert "auth.py" in impact.affected_paths


def test_noncore_change_remains_unknown(repository):
    root, base = repository

    (root / "formatter.py").write_text(
        "def format_text(value): return repr(value)",
        encoding="utf-8",
    )

    head = commit(root, "Modify formatter")

    classification = classify_commit(analyze_commit_semantics(root, base, head))

    impact = assess_direct_core_impact(
        classification,
        discover_core(root, base),
        discover_core(root, head),
    )

    assert impact.state == "unknown"
    assert impact.affected_paths == ()


def test_invalid_source_marks_inventory_incomplete(repository):
    root, _base = repository

    (root / "broken.py").write_text(
        "def invalid(",
        encoding="utf-8",
    )

    head = commit(root, "Invalid source")

    result = discover_core(root, head)

    assert not result.python_scan_complete
    assert "broken.py:analysis_failed" in result.unresolved


def test_commit_mismatch_rejected(repository):
    root, base = repository

    (root / "formatter.py").write_text(
        "VALUE = 100",
        encoding="utf-8",
    )

    head = commit(root, "Modify source")

    classification = classify_commit(analyze_commit_semantics(root, base, head))

    inventory = discover_core(root, base)

    with pytest.raises(ValueError):
        assess_direct_core_impact(
            classification,
            inventory,
            inventory,
        )


def test_scan_limit(repository, monkeypatch):
    root, base = repository

    monkeypatch.setattr(
        "backend.app.intelligence.core_discovery.MAX_SCAN_FILES",
        1,
    )

    result = discover_core(root, base)

    assert not result.python_scan_complete
    assert "file_scan_limit" in result.unresolved


def test_source_is_not_executed():
    result = inspect_python(
        "service.py",
        "raise RuntimeError('Must not execute')",
    )

    assert result == ()


def test_persistent_core_inventory_roundtrip(repository):
    from backend.app.intelligence.persistent_core_cache import (
        PersistentCoreInventoryCache,
    )

    root, base = repository
    path = root / ".git" / "core.cache"
    secret = b"a" * 32

    first = PersistentCoreInventoryCache(root, path, secret)
    expected = discover_core(root, base, cache=first)

    assert first.flush()

    second = PersistentCoreInventoryCache(root, path, secret)
    actual = discover_core(root, base, cache=second)

    assert actual == expected
    assert second.statistics()["persistent_hits"] == 2
    assert second.statistics()["misses"] == 0


def test_persistent_core_avoids_reparsing(repository, monkeypatch):
    from backend.app.intelligence.persistent_core_cache import (
        PersistentCoreInventoryCache,
    )

    root, base = repository
    path = root / ".git" / "core.cache"
    secret = b"a" * 32

    first = PersistentCoreInventoryCache(root, path, secret)
    expected = discover_core(root, base, cache=first)

    assert first.flush()

    def forbidden(*args, **kwargs):
        raise AssertionError("Cached source parsed again")

    monkeypatch.setattr(
        "backend.app.intelligence.core_discovery.inspect_python",
        forbidden,
    )

    second = PersistentCoreInventoryCache(root, path, secret)

    assert discover_core(root, base, cache=second) == expected
    assert second.statistics()["persistent_hits"] == 2


def test_persistent_core_changed_blob(repository):
    from backend.app.intelligence.persistent_core_cache import (
        PersistentCoreInventoryCache,
    )

    root, base = repository
    path = root / ".git" / "core.cache"
    secret = b"a" * 32

    first = PersistentCoreInventoryCache(root, path, secret)
    discover_core(root, base, cache=first)

    assert first.flush()

    (root / "formatter.py").write_text(
        "def authenticate(user): return True\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify formatter")

    second = PersistentCoreInventoryCache(root, path, secret)

    assert discover_core(root, head, cache=second) == discover_core(
        root,
        head,
    )

    assert second.statistics()["persistent_hits"] == 1
    assert second.statistics()["misses"] == 1


def test_persistent_core_corruption(repository):
    from backend.app.intelligence.persistent_core_cache import (
        PersistentCoreInventoryCache,
    )

    root, base = repository
    path = root / ".git" / "core.cache"
    secret = b"a" * 32

    first = PersistentCoreInventoryCache(root, path, secret)
    expected = discover_core(root, base, cache=first)

    assert first.flush()

    path.write_bytes(b"corrupted-cache")

    second = PersistentCoreInventoryCache(root, path, secret)

    assert discover_core(root, base, cache=second) == expected
    assert second.statistics()["persistent_hits"] == 0


def test_persistent_core_invalid_typed_evidence(repository):
    from backend.app.intelligence.persistent_core_cache import (
        PersistentCoreInventoryCache,
    )

    root, base = repository
    path = root / ".git" / "core.cache"
    secret = b"a" * 32

    first = PersistentCoreInventoryCache(root, path, secret)

    blob = git(root, "rev-parse", f"{base}:auth.py")

    identity = first.store.make_key(*first.key("auth.py", blob, "100644"))

    first.store.save(
        {
            identity: {
                "source_size": -1,
                "evidence": [],
            },
        }
    )

    second = PersistentCoreInventoryCache(root, path, secret)

    assert discover_core(root, base, cache=second) == discover_core(
        root,
        base,
    )

    assert second.statistics()["invalid_entries"] == 1


def test_persistent_core_wrong_secret(repository):
    from backend.app.intelligence.persistent_core_cache import (
        PersistentCoreInventoryCache,
    )

    root, base = repository
    path = root / ".git" / "core.cache"

    first = PersistentCoreInventoryCache(root, path, b"a" * 32)
    expected = discover_core(root, base, cache=first)

    assert first.flush()

    second = PersistentCoreInventoryCache(root, path, b"b" * 32)

    assert discover_core(root, base, cache=second) == expected
    assert second.statistics()["persistent_hits"] == 0


def test_persistent_core_preserves_source_budget(repository, monkeypatch):
    from backend.app.intelligence.persistent_core_cache import (
        PersistentCoreInventoryCache,
    )

    root, base = repository
    path = root / ".git" / "core.cache"
    secret = b"a" * 32

    first = PersistentCoreInventoryCache(root, path, secret)
    discover_core(root, base, cache=first)

    assert first.flush()

    monkeypatch.setattr(
        "backend.app.intelligence.core_discovery.MAX_SCAN_BYTES",
        1,
    )

    second = PersistentCoreInventoryCache(root, path, secret)
    actual = discover_core(root, base, cache=second)
    expected = discover_core(root, base)

    assert actual == expected
    assert not actual.python_scan_complete
