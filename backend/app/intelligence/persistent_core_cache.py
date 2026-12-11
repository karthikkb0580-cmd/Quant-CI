import sys
from dataclasses import asdict

from backend.app.intelligence.cache_identity import analyzer_fingerprint
from backend.app.intelligence.core_discovery import (
    CORE_DISCOVERY_VERSION,
    CachedCoreFile,
    CoreEvidence,
    CoreInventoryCache,
)
from backend.app.intelligence.persistent_evidence import PersistentEvidenceStore
from backend.app.intelligence.semantic_diff import MAX_SOURCE_BYTES

CACHE_SCHEMA_VERSION = "core-evidence-v1"

EVIDENCE_KINDS = frozenset(
    {
        "security_path",
        "database_path",
        "entry_point_path",
        "security_function",
        "api_entry_point",
        "application_constructor",
        "database_operation",
        "main_entry_point",
    }
)


def valid_integer(value, minimum, maximum):
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and minimum <= value <= maximum
    )


def decode_core_entry(record):
    if not isinstance(record, dict):
        return None

    if set(record) != {"source_size", "evidence"}:
        return None

    size = record["source_size"]
    raw = record["evidence"]

    if not valid_integer(size, 0, MAX_SOURCE_BYTES):
        return None

    if not isinstance(raw, list) or len(raw) > 128:
        return None

    evidence = []

    for item in raw:
        if not isinstance(item, dict):
            return None

        if set(item) != {"kind", "symbol", "line"}:
            return None

        kind = item["kind"]
        symbol = item["symbol"]
        line = item["line"]

        if not isinstance(kind, str) or kind not in EVIDENCE_KINDS:
            return None

        if not isinstance(symbol, str) or len(symbol) > 1024:
            return None

        if not valid_integer(line, 0, size + 1):
            return None

        evidence.append(CoreEvidence(kind, symbol, line))

    canonical = tuple(
        sorted(
            set(evidence),
            key=lambda item: (
                item.kind,
                item.symbol,
                item.line,
            ),
        )
    )

    if tuple(evidence) != canonical:
        return None

    return CachedCoreFile(
        source_size=size,
        evidence=canonical,
    )


class PersistentCoreInventoryCache(CoreInventoryCache):
    def __init__(
        self,
        root,
        cache_path,
        secret,
        max_entries=1024,
    ):
        super().__init__(root, max_entries=max_entries)

        scope = PersistentEvidenceStore.make_key(
            CACHE_SCHEMA_VERSION,
            CORE_DISCOVERY_VERSION,
            str(self.root),
            sys.implementation.name,
            tuple(sys.version_info),
            analyzer_fingerprint(),
        )

        self.store = PersistentEvidenceStore(
            cache_path,
            scope,
            secret,
        )

        self.restored = self.store.load()
        self.persistent_hits = 0
        self.invalid_entries = 0

    def lookup(self, path, blob, mode):
        key = self.key(path, blob, mode)

        if key in self.entries:
            return super().lookup(path, blob, mode)

        identity = self.store.make_key(*key)
        record = self.restored.pop(identity, None)

        if record is not None:
            entry = decode_core_entry(record)

            if entry is None:
                self.invalid_entries += 1
            else:
                super().remember(
                    path,
                    blob,
                    mode,
                    entry.source_size,
                    entry.evidence,
                )

                self.persistent_hits += 1

        return super().lookup(path, blob, mode)

    def flush(self):
        entries = {
            self.store.make_key(*key): {
                "source_size": entry.source_size,
                "evidence": [asdict(item) for item in entry.evidence],
            }
            for key, entry in self.entries.items()
        }

        return self.store.merge_save(entries)

    def statistics(self):
        return {
            **super().statistics(),
            "persistent_hits": self.persistent_hits,
            "invalid_entries": self.invalid_entries,
            "restored_entries_remaining": len(self.restored),
        }
