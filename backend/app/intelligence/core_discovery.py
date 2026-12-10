import ast
from collections import OrderedDict
from dataclasses import dataclass
from functools import partial
from pathlib import Path, PurePosixPath

from backend.app.intelligence.change_classifier import (
    CommitClassification,
    path_categories,
)
from backend.app.intelligence.commit_diff import (
    CommitDiffError,
    run_git,
    validate_path,
    verify_commit,
)
from backend.app.intelligence.commit_semantics import read_blob
from backend.app.intelligence.semantic_diff import parse_source

CORE_DISCOVERY_VERSION = "quantci-core-v1"
MAX_SCAN_FILES = 1000
MAX_SCAN_BYTES = 16_000_000

ROUTE_METHODS = frozenset(
    {
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "options",
        "head",
        "route",
        "websocket",
        "api_route",
    }
)

ROUTE_RECEIVERS = frozenset(
    {
        "app",
        "router",
        "api",
        "blueprint",
        "bp",
    }
)

SECURITY_FUNCTIONS = frozenset(
    {
        "authenticate",
        "authorize",
        "login",
        "logout",
        "verify_token",
        "validate_token",
        "verify_password",
        "hash_password",
        "check_permission",
        "require_admin",
        "get_current_user",
        "create_access_token",
    }
)

DATABASE_RECEIVERS = frozenset(
    {
        "db",
        "session",
        "connection",
        "conn",
        "cursor",
        "engine",
    }
)

DATABASE_OPERATIONS = frozenset(
    {
        "execute",
        "executemany",
        "commit",
        "rollback",
        "flush",
        "delete",
        "insert",
        "update",
    }
)


@dataclass(frozen=True)
class CoreEvidence:
    kind: str
    symbol: str
    line: int


@dataclass(frozen=True)
class CoreCandidate:
    path: str
    evidence: tuple[CoreEvidence, ...]


@dataclass(frozen=True)
class CoreInventory:
    commit_sha: str
    analyzer_version: str
    scanned_files: int
    python_scan_complete: bool
    candidates: tuple[CoreCandidate, ...]
    unresolved: tuple[str, ...]


@dataclass(frozen=True)
class DirectCoreImpact:
    state: str
    affected_paths: tuple[str, ...]
    reasons: tuple[str, ...]


def terminal_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        return node.attr

    return ""


def inspect_python(path, source):
    tree = parse_source(source)
    categories = path_categories(path)
    evidence = set()

    if "security" in categories:
        evidence.add(CoreEvidence("security_path", "", 0))

    if "database" in categories:
        evidence.add(CoreEvidence("database_path", "", 0))

    if PurePosixPath(path).name in {
        "main.py",
        "app.py",
        "wsgi.py",
        "asgi.py",
        "__main__.py",
    }:
        evidence.add(CoreEvidence("entry_point_path", "", 0))

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.casefold() in SECURITY_FUNCTIONS:
                evidence.add(
                    CoreEvidence(
                        "security_function",
                        node.name,
                        node.lineno,
                    )
                )

            for decorator in node.decorator_list:
                target = (
                    decorator.func if isinstance(decorator, ast.Call) else decorator
                )

                if (
                    isinstance(target, ast.Attribute)
                    and target.attr.casefold() in ROUTE_METHODS
                    and terminal_name(target.value).casefold() in ROUTE_RECEIVERS
                ):
                    evidence.add(
                        CoreEvidence(
                            "api_entry_point",
                            node.name,
                            decorator.lineno,
                        )
                    )

        if isinstance(node, ast.Call):
            name = terminal_name(node.func).casefold()

            if name in {
                "fastapi",
                "flask",
                "starlette",
                "get_wsgi_application",
                "get_asgi_application",
            }:
                evidence.add(
                    CoreEvidence(
                        "application_constructor",
                        name,
                        node.lineno,
                    )
                )

            if (
                isinstance(node.func, ast.Attribute)
                and name in DATABASE_OPERATIONS
                and terminal_name(node.func.value).casefold() in DATABASE_RECEIVERS
            ):
                evidence.add(
                    CoreEvidence(
                        "database_operation",
                        name,
                        node.lineno,
                    )
                )

        if (
            isinstance(node, ast.Compare)
            and isinstance(node.left, ast.Name)
            and node.left.id == "__name__"
            and len(node.ops) == 1
            and isinstance(node.ops[0], ast.Eq)
            and len(node.comparators) == 1
            and isinstance(node.comparators[0], ast.Constant)
            and node.comparators[0].value == "__main__"
        ):
            evidence.add(
                CoreEvidence(
                    "main_entry_point",
                    "__main__",
                    node.lineno,
                )
            )

    return tuple(
        sorted(
            evidence,
            key=lambda item: (
                item.kind,
                item.symbol,
                item.line,
            ),
        )
    )


@dataclass(frozen=True)
class CachedCoreFile:
    source_size: int
    evidence: tuple[CoreEvidence, ...]


class CoreInventoryCache:
    def __init__(self, root, max_entries=1024):
        if max_entries < 1 or max_entries > 4096:
            raise ValueError("Invalid cache capacity")

        self.root = Path(root).resolve()
        self.max_entries = max_entries
        self.entries = OrderedDict()
        self.hits = 0
        self.misses = 0

    def key(self, path, blob, mode):
        return (
            CORE_DISCOVERY_VERSION,
            path,
            blob,
            mode,
        )

    def lookup(self, path, blob, mode):
        key = self.key(path, blob, mode)
        entry = self.entries.get(key)

        if entry is None:
            self.misses += 1
            return None

        self.entries.move_to_end(key)
        self.hits += 1

        return entry

    def remember(self, path, blob, mode, source_size, evidence):
        if len(evidence) > 128:
            return

        key = self.key(path, blob, mode)

        self.entries[key] = CachedCoreFile(
            source_size=source_size,
            evidence=evidence,
        )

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


def discover_core(root, commit_sha, *, cache=None, blob_store=None):
    root = Path(root).resolve()

    if cache is not None and cache.root != root:
        raise ValueError("Core inventory cache repository mismatch")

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

    candidates = []
    unresolved = []
    scanned = 0
    attempted = 0
    reader = (
        read_blob if blob_store is None else partial(read_blob, blob_store=blob_store)
    )

    remaining = MAX_SCAN_BYTES

    for record in raw.split(b"\x00"):
        if not record:
            continue

        try:
            metadata, raw_path = record.split(b"\t", 1)
            mode, kind, blob = metadata.decode("ascii").split()
            path = validate_path(raw_path.decode("utf-8"))
        except ValueError, UnicodeError:
            unresolved.append("invalid_tree_entry")
            continue

        if not path.endswith(".py"):
            continue

        if "test" in path_categories(path):
            continue

        if attempted >= MAX_SCAN_FILES:
            unresolved.append("file_scan_limit")
            break

        attempted += 1

        if kind != "blob" or mode not in {"100644", "100755"}:
            unresolved.append(f"{path}:unsupported_file_type")
            continue

        try:
            entry = cache.lookup(path, blob, mode) if cache is not None else None

            if entry is not None:
                if entry.source_size > remaining:
                    raise CommitDiffError("Source acquisition limit exceeded")

                remaining -= entry.source_size
                evidence = entry.evidence

            else:
                source = reader(
                    root,
                    blob,
                    mode,
                    remaining,
                )

                if source is None:
                    unresolved.append(f"{path}:missing_source")
                    continue

                source_size = len(source)
                remaining -= source_size

                evidence = inspect_python(path, source)

                if cache is not None:
                    cache.remember(
                        path,
                        blob,
                        mode,
                        source_size,
                        evidence,
                    )

            scanned += 1

        except (
            CommitDiffError,
            SyntaxError,
            ValueError,
            UnicodeError,
            RecursionError,
            OverflowError,
        ):
            unresolved.append(f"{path}:analysis_failed")
            continue

        if evidence:
            candidates.append(
                CoreCandidate(
                    path=path,
                    evidence=evidence,
                )
            )

    return CoreInventory(
        commit_sha=sha,
        analyzer_version=CORE_DISCOVERY_VERSION,
        scanned_files=scanned,
        python_scan_complete=not unresolved and scanned > 0,
        candidates=tuple(sorted(candidates, key=lambda item: item.path)),
        unresolved=tuple(sorted(set(unresolved))),
    )


def assess_direct_core_impact(
    classification: CommitClassification,
    base: CoreInventory,
    head: CoreInventory,
) -> DirectCoreImpact:
    if (
        classification.base_sha != base.commit_sha
        or classification.head_sha != head.commit_sha
    ):
        raise ValueError("Core inventory commit mismatch")

    base_paths = {item.path for item in base.candidates}

    head_paths = {item.path for item in head.candidates}

    affected = set()

    for item in classification.files:
        previous_path = item.previous_path or item.path

        if previous_path in base_paths:
            affected.add(previous_path)

        if item.path in head_paths:
            affected.add(item.path)

    reasons = set()

    if not base.python_scan_complete or not head.python_scan_complete:
        reasons.add("core_inventory_incomplete")

    if classification.analysis_unresolved:
        reasons.add("change_analysis_unresolved")

    if affected:
        reasons.add("direct_core_candidate_match")

        return DirectCoreImpact(
            state="candidate_detected",
            affected_paths=tuple(sorted(affected)),
            reasons=tuple(sorted(reasons)),
        )

    reasons.add("no_direct_candidate_match")
    reasons.add("transitive_impact_not_established")

    return DirectCoreImpact(
        state="unknown",
        affected_paths=(),
        reasons=tuple(sorted(reasons)),
    )
