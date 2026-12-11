import pytest

from backend.app.intelligence import persistent_evidence
from backend.app.intelligence.persistent_evidence import (
    PersistentEvidenceStore,
)

SECRET = b"a" * 32


def create_store(tmp_path, scope="repository-a"):
    return PersistentEvidenceStore(
        tmp_path / "evidence.cache",
        scope,
        SECRET,
    )


def test_missing_cache(tmp_path):
    assert create_store(tmp_path).load() == {}


def test_persistent_roundtrip(tmp_path):
    first = create_store(tmp_path)

    entries = {
        "blob-a": {
            "source_size": 100,
            "imports": ["app.service"],
        },
    }

    first.save(entries)

    second = create_store(tmp_path)

    assert second.load() == entries


def test_repository_isolation(tmp_path):
    first = create_store(tmp_path, "repository-a")
    first.save({"blob": {"source_size": 20}})

    second = create_store(tmp_path, "repository-b")

    assert second.load() == {}


def test_invalid_signature(tmp_path):
    store = create_store(tmp_path)
    store.save({"blob": {"source_size": 20}})

    raw = store.path.read_bytes()

    store.path.write_bytes(raw + b"tampered")

    assert store.load() == {}


def test_invalid_secret(tmp_path):
    first = create_store(tmp_path)
    first.save({"blob": {"source_size": 20}})

    second = PersistentEvidenceStore(
        first.path,
        "repository-a",
        b"b" * 32,
    )

    assert second.load() == {}


def test_corrupted_cache(tmp_path):
    store = create_store(tmp_path)

    store.path.write_bytes(b"invalid-cache")

    assert store.load() == {}


def test_short_secret_rejected(tmp_path):
    with pytest.raises(ValueError):
        PersistentEvidenceStore(
            tmp_path / "cache",
            "repository",
            b"short",
        )


def test_entry_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(
        persistent_evidence,
        "MAX_CACHE_ENTRIES",
        2,
    )

    store = create_store(tmp_path)

    with pytest.raises(ValueError):
        store.save({"a": {}, "b": {}, "c": {}})


def test_byte_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(
        persistent_evidence,
        "MAX_CACHE_BYTES",
        256,
    )

    store = create_store(tmp_path)

    with pytest.raises(ValueError):
        store.save({"blob": "x" * 1024})


def test_oversized_cache_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(
        persistent_evidence,
        "MAX_CACHE_BYTES",
        128,
    )

    store = create_store(tmp_path)
    store.path.write_bytes(b"x" * 1024)

    assert store.load() == {}


def test_atomic_replacement(tmp_path):
    store = create_store(tmp_path)

    store.save({"old": {"source_size": 10}})
    store.save({"new": {"source_size": 20}})

    assert store.load() == {
        "new": {"source_size": 20},
    }

    assert list(tmp_path.glob(".evidence-*")) == []


def test_cache_key_deterministic():
    first = PersistentEvidenceStore.make_key(
        "analyzer-v1",
        "app/service.py",
        "blob",
        "100644",
    )

    second = PersistentEvidenceStore.make_key(
        "analyzer-v1",
        "app/service.py",
        "blob",
        "100644",
    )

    assert first == second


@pytest.mark.parametrize(
    "parts",
    [
        ("analyzer-v2", "app/service.py", "blob", "100644"),
        ("analyzer-v1", "app/other.py", "blob", "100644"),
        ("analyzer-v1", "app/service.py", "new-blob", "100644"),
        ("analyzer-v1", "app/service.py", "blob", "100755"),
    ],
)
def test_cache_key_invalidation(parts):
    original = PersistentEvidenceStore.make_key(
        "analyzer-v1",
        "app/service.py",
        "blob",
        "100644",
    )

    assert PersistentEvidenceStore.make_key(*parts) != original
