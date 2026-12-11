from dataclasses import replace

import pytest

from backend.app.intelligence.change_classifier import (
    CommitClassification,
    FileClassification,
)
from backend.app.intelligence.commit_dependency_graph import (
    CommitDependencyGraph,
)
from backend.app.intelligence.core_discovery import (
    CoreCandidate,
    CoreEvidence,
    CoreInventory,
)
from backend.app.intelligence.nonimpact import assess_static_nonimpact

BASE = "a" * 40
HEAD = "b" * 40


@pytest.fixture
def evidence():
    change = FileClassification(
        path="formatter.py",
        previous_path=None,
        categories=("application_logic",),
        signals=("implementation_changed",),
        analysis_unresolved=False,
    )

    classification = CommitClassification(
        base_sha=BASE,
        head_sha=HEAD,
        classifier_version="test",
        categories=("application_logic",),
        documentation_candidate=False,
        risk_signals_present=True,
        analysis_unresolved=False,
        files=(change,),
    )

    graph = CommitDependencyGraph(
        commit_sha=BASE,
        analyzer_version="test",
        paths=("auth.py", "formatter.py"),
        edges=(),
        unresolved=(),
    )

    inventory = CoreInventory(
        commit_sha=BASE,
        analyzer_version="test",
        scanned_files=2,
        python_scan_complete=True,
        candidates=(
            CoreCandidate(
                path="auth.py",
                evidence=(
                    CoreEvidence(
                        "security_function",
                        "authenticate",
                        1,
                    ),
                ),
            ),
        ),
        unresolved=(),
    )

    return (
        classification,
        graph,
        replace(graph, commit_sha=HEAD),
        inventory,
        replace(inventory, commit_sha=HEAD),
    )


def test_isolated_static_candidate(evidence):
    result = assess_static_nonimpact(*evidence)

    assert result.state == "static_nonimpact_candidate"
    assert result.full_suite_required
    assert "runtime_nonimpact_not_proven" in result.reasons


def test_transitive_core_impact(evidence):
    classification, base, head, first, second = evidence

    head = replace(
        head,
        edges=(("auth.py", "formatter.py"),),
    )

    result = assess_static_nonimpact(
        classification,
        base,
        head,
        first,
        second,
    )

    assert result.state == "core_affected"
    assert result.full_suite_required


def test_direct_core_impact(evidence):
    classification, *remaining = evidence

    change = replace(
        classification.files[0],
        path="auth.py",
    )

    classification = replace(
        classification,
        files=(change,),
    )

    result = assess_static_nonimpact(
        classification,
        *remaining,
    )

    assert result.state == "core_affected"


def test_incomplete_dependency_graph(evidence):
    classification, base, head, first, second = evidence

    head = replace(
        head,
        unresolved=("missing.py:parse_failed",),
    )

    result = assess_static_nonimpact(
        classification,
        base,
        head,
        first,
        second,
    )

    assert result.state == "unknown"
    assert "dependency_graph_incomplete" in result.reasons


def test_incomplete_core_inventory(evidence):
    classification, base, head, first, second = evidence

    second = replace(
        second,
        python_scan_complete=False,
    )

    result = assess_static_nonimpact(
        classification,
        base,
        head,
        first,
        second,
    )

    assert result.state == "unknown"


def test_empty_core_inventory(evidence):
    classification, base, head, first, second = evidence

    result = assess_static_nonimpact(
        classification,
        base,
        head,
        replace(first, candidates=()),
        replace(second, candidates=()),
    )

    assert result.state == "unknown"


@pytest.mark.parametrize(
    "signal",
    [
        "imports_changed",
        "module_scope_changed",
        "symbol_signature_changed",
        "decorators_changed",
        "file_added",
        "file_deleted",
        "file_renamed",
        "file_mode_changed",
        "semantic_analysis_unavailable",
    ],
)
def test_sensitive_signal_blocks_candidate(evidence, signal):
    classification, *remaining = evidence

    change = replace(
        classification.files[0],
        signals=(signal,),
    )

    classification = replace(
        classification,
        files=(change,),
    )

    result = assess_static_nonimpact(
        classification,
        *remaining,
    )

    assert result.state == "unknown"
    assert result.full_suite_required
    assert signal in result.reasons


def test_missing_graph_source(evidence):
    classification, base, head, first, second = evidence

    head = replace(
        head,
        paths=("auth.py",),
    )

    result = assess_static_nonimpact(
        classification,
        base,
        head,
        first,
        second,
    )

    assert result.state == "unknown"
    assert "changed_source_missing_from_graph" in result.reasons


def test_unresolved_classification(evidence):
    classification, *remaining = evidence

    classification = replace(
        classification,
        analysis_unresolved=True,
    )

    result = assess_static_nonimpact(
        classification,
        *remaining,
    )

    assert result.state == "unknown"


def test_empty_change_inventory(evidence):
    classification, *remaining = evidence

    classification = replace(
        classification,
        files=(),
    )

    result = assess_static_nonimpact(
        classification,
        *remaining,
    )

    assert result.state == "unknown"


def test_commit_mismatch_rejected(evidence):
    classification, base, head, first, second = evidence

    head = replace(head, commit_sha="c" * 40)

    with pytest.raises(ValueError, match="commit mismatch"):
        assess_static_nonimpact(
            classification,
            base,
            head,
            first,
            second,
        )
