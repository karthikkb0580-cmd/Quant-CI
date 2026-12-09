from dataclasses import dataclass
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
    build_module_graph_from_paths,
)
from backend.app.intelligence.semantic_diff import parse_source

GRAPH_VERSION = "quantci-commit-graph-v1"
MAX_GRAPH_FILES = 1000
MAX_GRAPH_SOURCE_BYTES = 16_000_000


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


def build_commit_dependency_graph(root, commit_sha):
    root = Path(root).resolve()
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

    remaining = MAX_GRAPH_SOURCE_BYTES

    def load_tree(_relative, entry):
        nonlocal remaining

        blob, mode = entry

        source = read_blob(
            root,
            blob,
            mode,
            remaining,
        )

        if source is None:
            return None, "missing_source"

        remaining -= len(source)

        return parse_source(source), None

    graph = build_module_graph_from_paths(
        paths,
        load_tree,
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
