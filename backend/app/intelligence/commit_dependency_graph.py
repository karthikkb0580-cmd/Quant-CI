from collections import OrderedDict
from dataclasses import dataclass
from functools import partial
from pathlib import Path, PurePosixPath

from backend.app.intelligence.commit_diff import (
    CommitDiffError,
    run_git,
    validate_path,
    verify_commit,
)
from backend.app.intelligence.commit_semantics import read_blob
from backend.app.intelligence.module_graph import (
    EXCLUDED,
    _parse_imports,
    build_module_graph_from_paths,
)
from backend.app.intelligence.semantic_diff import parse_source

GRAPH_VERSION = "quantci-commit-graph-v2"
MAX_GRAPH_FILES = 1000
MAX_GRAPH_SOURCE_BYTES = 16_000_000


@dataclass(frozen=True)
class CachedImportEvidence:
    source_size: int
    imports: tuple[str, ...]


class DependencyGraphCache:
    def __init__(self, root, max_entries=2048):
        if not 1 <= max_entries <= 4096:
            raise ValueError("Invalid cache capacity")

        self.root = Path(root).resolve()
        self.max_entries = max_entries
        self.entries = OrderedDict()
        self.hits = 0
        self.misses = 0

    def lookup(self, key):
        entry = self.entries.get(key)

        if entry is None:
            self.misses += 1
            return None

        self.entries.move_to_end(key)
        self.hits += 1

        return entry

    def remember(self, key, entry):
        if len(entry.imports) > 512 or sum(map(len, entry.imports)) > 8192:
            return

        self.entries[key] = entry
        self.entries.move_to_end(key)

        while len(self.entries) > self.max_entries:
            self.entries.popitem(last=False)

    def statistics(self):
        return {
            "entries": len(self.entries),
            "hits": self.hits,
            "misses": self.misses,
            "max_entries": self.max_entries,
        }


@dataclass(frozen=True)
class CommitDependencyGraph:
    commit_sha: str
    analyzer_version: str
    paths: tuple[str, ...]
    edges: tuple[tuple[str, str], ...]
    unresolved: tuple[str, ...]

    @property
    def complete(self):
        return bool(self.paths) and not self.unresolved


def build_commit_dependency_graph(
    root,
    commit_sha,
    *,
    cache=None,
    blob_store=None,
):
    root = Path(root).resolve()

    if cache is not None and cache.root != root:
        raise ValueError("Dependency graph cache repository mismatch")

    sha = verify_commit(root, commit_sha)

    raw = run_git(
        root,
        "ls-tree",
        "-r",
        "-z",
        "--full-tree",
        sha,
    )

    if raw and not raw.endswith(b"\x00"):
        raise CommitDiffError("Incomplete Git tree")

    paths = {}
    unresolved = set()

    for record in raw.split(b"\x00"):
        if not record:
            continue

        try:
            metadata, raw_path = record.split(b"\t", 1)
            mode, kind, blob = metadata.decode("ascii").split()
            path = validate_path(raw_path.decode("utf-8"))

        except ValueError, UnicodeError:
            unresolved.add("invalid_tree_entry")
            continue

        if not path.endswith(".py"):
            continue

        directories = PurePosixPath(path).parts[:-1]

        if any(part in EXCLUDED for part in directories):
            unresolved.add(f"{path}:excluded_directory")
            continue

        if len(paths) >= MAX_GRAPH_FILES:
            unresolved.add("graph_file_limit")
            break

        if kind != "blob" or mode not in {"100644", "100755"}:
            unresolved.add(f"{path}:unsupported_file_type")
            continue

        paths[path] = (blob, mode)

    reader = (
        read_blob if blob_store is None else partial(read_blob, blob_store=blob_store)
    )

    remaining = MAX_GRAPH_SOURCE_BYTES

    def load_imports(relative, entry, module, is_package):
        nonlocal remaining

        blob, mode = entry

        key = (
            GRAPH_VERSION,
            relative,
            blob,
            mode,
            module,
            is_package,
        )

        cached = cache.lookup(key) if cache is not None else None

        if cached is not None:
            if cached.source_size > remaining:
                raise CommitDiffError("Source acquisition limit exceeded")

            remaining -= cached.source_size

            return cached.imports, None

        source = reader(
            root,
            blob,
            mode,
            remaining,
        )

        if source is None:
            return None, "missing_source"

        source_size = len(source)
        remaining -= source_size

        tree = parse_source(source)

        imports = tuple(sorted(_parse_imports(tree, module, is_package)))

        if cache is not None:
            cache.remember(
                key,
                CachedImportEvidence(
                    source_size=source_size,
                    imports=imports,
                ),
            )

        return imports, None

    graph = build_module_graph_from_paths(
        paths,
        load_imports=load_imports,
    )

    for item in graph["skipped"]:
        unresolved.add(f"{item['path']}:{item['reason']}")

    module_to_path = graph["module_to_path"]

    edges = {
        (
            module_to_path[dependent],
            module_to_path[dependency],
        )
        for dependent, dependencies in graph["dependencies"].items()
        for dependency in dependencies
    }

    return CommitDependencyGraph(
        commit_sha=sha,
        analyzer_version=GRAPH_VERSION,
        paths=tuple(sorted(paths)),
        edges=tuple(sorted(edges)),
        unresolved=tuple(sorted(unresolved)),
    )
