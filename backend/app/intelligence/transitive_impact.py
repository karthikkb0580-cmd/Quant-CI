from collections import defaultdict, deque
from dataclasses import dataclass

from backend.app.intelligence.change_classifier import CommitClassification
from backend.app.intelligence.commit_dependency_graph import CommitDependencyGraph
from backend.app.intelligence.core_discovery import CoreInventory

IMPACT_VERSION = "quantci-transitive-impact-v1"


@dataclass(frozen=True)
class ImpactPath:
    snapshot: str
    changed_path: str
    core_path: str
    chain: tuple[str, ...]

    @property
    def dependency_distance(self):
        return len(self.chain) - 1


@dataclass(frozen=True)
class TransitiveCoreImpact:
    base_sha: str
    head_sha: str
    analyzer_version: str
    state: str
    direct_core_paths: tuple[str, ...]
    indirect_core_paths: tuple[str, ...]
    affected_paths: tuple[str, ...]
    evidence: tuple[ImpactPath, ...]
    reasons: tuple[str, ...]


def trace_snapshot(graph, inventory, changed_paths, snapshot):
    if graph.commit_sha != inventory.commit_sha:
        raise ValueError("Graph and core inventory commit mismatch")

    core_paths = {item.path for item in inventory.candidates}

    reverse = defaultdict(set)

    for dependent, dependency in graph.edges:
        reverse[dependency].add(dependent)

    known_paths = set(graph.paths) | core_paths

    seeds = sorted(set(changed_paths).intersection(known_paths))

    queue = deque(seeds)

    parents = {path: None for path in seeds}

    while queue:
        current = queue.popleft()

        for dependent in sorted(reverse.get(current, ())):
            if dependent in parents:
                continue

            parents[dependent] = current
            queue.append(dependent)

    evidence = []

    for target in sorted(core_paths.intersection(parents)):
        chain = [target]

        while parents[chain[-1]] is not None:
            chain.append(parents[chain[-1]])

        chain.reverse()

        evidence.append(
            ImpactPath(
                snapshot=snapshot,
                changed_path=chain[0],
                core_path=target,
                chain=tuple(chain),
            )
        )

    return tuple(sorted(parents)), tuple(evidence)


def assess_transitive_core_impact(
    classification: CommitClassification,
    base_graph: CommitDependencyGraph,
    head_graph: CommitDependencyGraph,
    base_inventory: CoreInventory,
    head_inventory: CoreInventory,
):
    if (
        classification.base_sha != base_graph.commit_sha
        or classification.head_sha != head_graph.commit_sha
        or classification.base_sha != base_inventory.commit_sha
        or classification.head_sha != head_inventory.commit_sha
    ):
        raise ValueError("Impact analysis commit mismatch")

    base_changes = {item.previous_path or item.path for item in classification.files}

    head_changes = {item.path for item in classification.files}

    base_affected, base_evidence = trace_snapshot(
        base_graph,
        base_inventory,
        base_changes,
        "base",
    )

    head_affected, head_evidence = trace_snapshot(
        head_graph,
        head_inventory,
        head_changes,
        "head",
    )

    evidence = base_evidence + head_evidence

    direct = {item.core_path for item in evidence if item.dependency_distance == 0}

    indirect = {item.core_path for item in evidence if item.dependency_distance > 0}

    reasons = set()

    if direct:
        reasons.add("direct_core_candidate_match")

    if indirect:
        reasons.add("transitive_core_candidate_match")

    if not base_graph.complete or not head_graph.complete:
        reasons.add("dependency_graph_incomplete")

    if (
        not base_inventory.python_scan_complete
        or not head_inventory.python_scan_complete
    ):
        reasons.add("core_inventory_incomplete")

    if classification.analysis_unresolved:
        reasons.add("change_analysis_unresolved")

    if not evidence:
        reasons.add("no_core_candidate_path_found")
        reasons.add("core_safety_not_proven")

    return TransitiveCoreImpact(
        base_sha=classification.base_sha,
        head_sha=classification.head_sha,
        analyzer_version=IMPACT_VERSION,
        state="candidate_detected" if evidence else "unknown",
        direct_core_paths=tuple(sorted(direct)),
        indirect_core_paths=tuple(sorted(indirect)),
        affected_paths=tuple(sorted(set(base_affected) | set(head_affected))),
        evidence=evidence,
        reasons=tuple(sorted(reasons)),
    )
