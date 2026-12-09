from dataclasses import replace

import pytest

from backend.app.intelligence.adaptive_policy import (
    ImpactEvidence,
    decide_execution,
)


@pytest.fixture
def verified():
    return ImpactEvidence(
        analysis_complete=True,
        core_impact="no",
        change_kind="functional",
        baseline_valid=True,
        inventory_complete=True,
        optimization_approved=True,
        fresh_full_required=False,
        security_or_config_risk=False,
        all_tests=frozenset(
            {
                "test_ui",
                "test_core",
                "test_other",
            }
        ),
        impacted_tests=frozenset({"test_ui"}),
        mandatory_tests=frozenset({"test_core"}),
    )


def test_default_is_full():
    result = decide_execution(ImpactEvidence())

    assert result.mode == "full"
    assert result.selected_test_ids is None


def test_selective_preserves_mandatory(verified):
    result = decide_execution(verified)

    assert result.mode == "selective"
    assert result.selected_test_ids == (
        "test_core",
        "test_ui",
    )


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        (
            {"core_impact": "yes"},
            "core_affected_or_unknown",
        ),
        (
            {"core_impact": "unknown"},
            "core_affected_or_unknown",
        ),
        (
            {"analysis_complete": False},
            "analysis_incomplete",
        ),
        (
            {"change_kind": "unknown"},
            "change_kind_unknown",
        ),
        (
            {"baseline_valid": False},
            "baseline_invalid",
        ),
        (
            {"inventory_complete": False},
            "test_inventory_unverified",
        ),
        (
            {"all_tests": frozenset()},
            "test_inventory_unverified",
        ),
        (
            {"optimization_approved": False},
            "optimization_not_approved",
        ),
        (
            {"fresh_full_required": True},
            "fresh_full_required",
        ),
        (
            {"security_or_config_risk": True},
            "security_or_config_risk",
        ),
        (
            {"mandatory_tests": frozenset({"missing"})},
            "required_tests_missing",
        ),
        (
            {"impacted_tests": frozenset({"missing"})},
            "required_tests_missing",
        ),
        (
            {"impacted_tests": frozenset()},
            "no_reliable_test_mapping",
        ),
        (
            {"change_kind": "documentation"},
            "documentation_classification_conflict",
        ),
    ],
)
def test_safety_fallback(verified, changes, reason):
    result = decide_execution(replace(verified, **changes))

    assert result.mode == "full"
    assert reason in result.reasons
    assert result.selected_test_ids is None


def test_documentation_only(verified):
    evidence = replace(
        verified,
        change_kind="documentation",
        impacted_tests=frozenset(),
        mandatory_tests=frozenset(),
    )

    result = decide_execution(evidence)

    assert result.mode == "minimal"
    assert result.selected_test_ids == ()


def test_documentation_preserves_mandatory(verified):
    evidence = replace(
        verified,
        change_kind="documentation",
        impacted_tests=frozenset(),
    )

    result = decide_execution(evidence)

    assert result.mode == "selective"
    assert result.selected_test_ids == ("test_core",)


def test_all_tests_required(verified):
    evidence = replace(
        verified,
        impacted_tests=verified.all_tests,
    )

    result = decide_execution(evidence)

    assert result.mode == "full"
    assert result.selected_test_ids is None


def test_deterministic_decision(verified):
    first = decide_execution(verified)
    second = decide_execution(verified)

    assert first == second
