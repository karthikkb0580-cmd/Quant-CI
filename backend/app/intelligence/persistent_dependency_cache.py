import sys

from backend.app.intelligence.cache_identity import analyzer_fingerprint
from backend.app.intelligence.commit_dependency_graph import (
    GRAPH_VERSION,
    CachedImportEvidence,
    DependencyGraphCache,
)
from backend.app.intelligence.persistent_evidence import PersistentEvidenceStore
from backend.app.intelligence.semantic_diff import MAX_SOURCE_BYTES

CACHE_SCHEMA_VERSION = "dependency-evidence-v1"


def decode_import_entry(record):
    if not isinstance(record, dict):
        return None

    if set(record) != {"source_size", "imports"}:
        return None

    size = record["source_size"]
    imports = record["imports"]

    if (
        not isinstance(size, int)
        or isinstance(size, bool)
        or not 0 <= size <= MAX_SOURCE_BYTES
    ):
        return None

    if not isinstance(imports, list) or len(imports) > 512:
        return None

    if not all(
        isinstance(name, str)
        and name
        and all(part.isidentifier() for part in name.split("."))
        for name in imports
    ):
        return None

    if sum(map(len, imports)) > 8192:
        return None

    canonical = tuple(sorted(set(imports)))

    if tuple(imports) != canonical:
        return None

    return CachedImportEvidence(
        source_size=size,
        imports=canonical,
    )


class PersistentDependencyGraphCache(DependencyGraphCache):
    def __init__(
        self,
        root,
        cache_path,
        secret,
        max_entries=2048,
    ):
        super().__init__(
            root,
            max_entries=max_entries,
        )

        scope = PersistentEvidenceStore.make_key(
            CACHE_SCHEMA_VERSION,
            GRAPH_VERSION,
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

    def lookup(self, key):
        if key in self.entries:
            return super().lookup(key)

        identity = self.store.make_key(*key)
        record = self.restored.pop(identity, None)

        if record is not None:
            entry = decode_import_entry(record)

            if entry is None:
                self.invalid_entries += 1
            else:
                super().remember(key, entry)
                self.persistent_hits += 1

        return super().lookup(key)

    def flush(self):
        entries = {
            self.store.make_key(*key): {
                "source_size": entry.source_size,
                "imports": list(entry.imports),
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
