from dataclasses import dataclass

from backend.app.intelligence.transitive_impact import (
    assess_transitive_core_impact,
)

NONIMPACT_VERSION = "quantci-static-nonimpact-v1"

BLOCKING_SIGNALS = frozenset(
    {
        "sensitive_or_unknown_category",
        "file_added",
        "file_deleted",
        "file_renamed",
        "file_type_changed",
        "file_mode_changed",
        "unsupported_file_mode",
        "semantic_analysis_unavailable",
        "imports_changed",
        "module_scope_changed",
        "symbol_signature_changed",
        "decorators_changed",
    }
)


@dataclass(frozen=True)
class NonImpactAssessment:
    base_sha: str
    head_sha: str
    analyzer_version: str
    state: str
    reasons: tuple[str, ...]
    changed_paths: tuple[str, ...]
    affected_paths: tuple[str, ...]
    full_suite_required: bool = True


def assess_static_nonimpact(
    classification,
    base_graph,
    head_graph,
    base_inventory,
    head_inventory,
):
    impact = assess_transitive_core_impact(
        classification,
        base_graph,
        head_graph,
        base_inventory,
        head_inventory,
    )
    return classify_static_nonimpact(
        classification, base_graph, head_graph, base_inventory, head_inventory, impact
    )


def classify_static_nonimpact(
    classification, base_graph, head_graph, base_inventory, head_inventory, impact
):
    if not (
        classification.base_sha
        == base_graph.commit_sha
        == base_inventory.commit_sha
        == impact.base_sha
        and classification.head_sha
        == head_graph.commit_sha
        == head_inventory.commit_sha
        == impact.head_sha
    ):
        raise ValueError("Static impact evidence commit mismatch")
    changed = tuple(sorted({item.path for item in classification.files}))

    reasons = set()

    def result(state):
        return NonImpactAssessment(
            base_sha=classification.base_sha,
            head_sha=classification.head_sha,
            analyzer_version=NONIMPACT_VERSION,
            state=state,
            reasons=tuple(sorted(reasons)),
            changed_paths=changed,
            affected_paths=impact.affected_paths,
        )

    if impact.state == "candidate_detected":
        reasons.update(impact.reasons)
        return result("core_affected")

    if not classification.files:
        reasons.add("empty_change_inventory")

    if classification.analysis_unresolved:
        reasons.add("change_analysis_incomplete")

    if not base_graph.complete or not head_graph.complete:
        reasons.add("dependency_graph_incomplete")

    if (
        not base_inventory.python_scan_complete
        or not head_inventory.python_scan_complete
    ):
        reasons.add("core_inventory_incomplete")

    if not base_inventory.candidates or not head_inventory.candidates:
        reasons.add("core_inventory_empty")

    base_paths = set(base_graph.paths)
    head_paths = set(head_graph.paths)

    for item in classification.files:
        if item.categories != ("application_logic",):
            reasons.add("unsupported_change_category")

        if item.analysis_unresolved:
            reasons.add("file_analysis_incomplete")

        if item.previous_path is not None:
            reasons.add("renamed_source")

        if not item.path.endswith(".py"):
            reasons.add("unsupported_source_language")

        if item.path not in base_paths or item.path not in head_paths:
            reasons.add("changed_source_missing_from_graph")

        reasons.update(BLOCKING_SIGNALS.intersection(item.signals))

    if reasons:
        return result("unknown")

    reasons.update(
        {
            "no_static_core_dependency_path",
            "runtime_nonimpact_not_proven",
            "full_suite_still_required",
        }
    )

    return result("static_nonimpact_candidate")
