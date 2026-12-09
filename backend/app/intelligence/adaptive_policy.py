from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class ImpactEvidence:
    analysis_complete: bool = False
    core_impact: Literal["yes", "no", "unknown"] = "unknown"
    change_kind: Literal["documentation", "functional", "unknown"] = "unknown"
    baseline_valid: bool = False
    inventory_complete: bool = False
    optimization_approved: bool = False
    fresh_full_required: bool = True
    security_or_config_risk: bool = True
    all_tests: frozenset[str] = frozenset()
    impacted_tests: frozenset[str] = frozenset()
    mandatory_tests: frozenset[str] = frozenset()


@dataclass(frozen=True)
class ExecutionPlan:
    mode: Literal["minimal", "selective", "full"]
    selected_test_ids: tuple[str, ...] | None
    reasons: tuple[str, ...]


def decide_execution(evidence: ImpactEvidence) -> ExecutionPlan:
    reasons = []

    if not evidence.analysis_complete:
        reasons.append("analysis_incomplete")

    if evidence.core_impact != "no":
        reasons.append("core_affected_or_unknown")

    if evidence.change_kind not in {"documentation", "functional"}:
        reasons.append("change_kind_unknown")

    if not evidence.baseline_valid:
        reasons.append("baseline_invalid")

    if not evidence.inventory_complete or not evidence.all_tests:
        reasons.append("test_inventory_unverified")

    if not evidence.optimization_approved:
        reasons.append("optimization_not_approved")

    if evidence.fresh_full_required:
        reasons.append("fresh_full_required")

    if evidence.security_or_config_risk:
        reasons.append("security_or_config_risk")

    required = evidence.impacted_tests | evidence.mandatory_tests

    if required - evidence.all_tests:
        reasons.append("required_tests_missing")

    if evidence.change_kind == "documentation" and evidence.impacted_tests:
        reasons.append("documentation_classification_conflict")

    if reasons:
        return ExecutionPlan("full", None, tuple(reasons))

    if evidence.change_kind == "documentation" and not required:
        return ExecutionPlan(
            "minimal",
            (),
            ("verified_documentation_only",),
        )

    if evidence.change_kind == "functional" and not evidence.impacted_tests:
        return ExecutionPlan(
            "full",
            None,
            ("no_reliable_test_mapping",),
        )

    if required == evidence.all_tests:
        return ExecutionPlan(
            "full",
            None,
            ("all_tests_required",),
        )

    return ExecutionPlan(
        "selective",
        tuple(sorted(required)),
        (
            "verified_isolated_impact",
            "mandatory_tests_preserved",
        ),
    )
