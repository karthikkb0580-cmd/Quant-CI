import pytest

from backend.app.intelligence.dependency_graph import (
    build_dependency_graph,
)
from backend.app.intelligence.evaluation import evaluate_selection


def test_dependency_graph(tmp_path):
    (tmp_path / "core.py").write_text(
        "VALUE = 1",
        encoding="utf-8",
    )

    (tmp_path / "service.py").write_text(
        "from core import VALUE",
        encoding="utf-8",
    )

    graph = build_dependency_graph(tmp_path)

    assert graph["node_count"] == 2
    assert graph["edge_count"] == 1
    assert graph["edges"][0]["source"] == "service"
    assert graph["edges"][0]["target"] == "core"


def test_relative_import(tmp_path):
    package = tmp_path / "app"
    package.mkdir()

    (package / "__init__.py").write_text(
        "",
        encoding="utf-8",
    )

    (package / "core.py").write_text(
        "VALUE = 1",
        encoding="utf-8",
    )

    (package / "service.py").write_text(
        "from .core import VALUE",
        encoding="utf-8",
    )

    graph = build_dependency_graph(tmp_path)

    edges = {
        (edge["source"], edge["target"])
        for edge in graph["edges"]
    }

    assert ("app.service", "app.core") in edges


def test_evaluation_perfect_recall():
    result = evaluate_selection(
        ["test_a", "test_b", "test_c"],
        ["test_a", "test_b"],
        {
            "test_a": "failed",
            "test_b": "passed",
            "test_c": "passed",
        },
    )

    assert result["failure_recall"] == 1.0
    assert result["missed_failures"] == 0


def test_evaluation_missed_failure():
    result = evaluate_selection(
        ["test_a", "test_b"],
        ["test_a"],
        {
            "test_a": "passed",
            "test_b": "failed",
        },
    )

    assert result["failure_recall"] == 0.0
    assert result["missed_failures"] == 1
    assert result["safe_selection_on_supplied_labels"] is False


def test_no_failures_recall_undefined():
    result = evaluate_selection(
        ["test_a", "test_b"],
        ["test_a"],
        {
            "test_a": "passed",
            "test_b": "passed",
        },
    )

    assert result["failure_recall"] is None


def test_invalid_outcomes():
    with pytest.raises(ValueError):
        evaluate_selection(
            ["test_a"],
            ["test_a"],
            {"test_a": "unknown"},
        )


def test_unknown_selected_test():
    with pytest.raises(ValueError):
        evaluate_selection(
            ["test_a"],
            ["test_b"],
            {"test_a": "passed"},
        )


def test_empty_selection():
    result = evaluate_selection(
        ["test_a"],
        [],
        {"test_a": "failed"},
    )

    assert result["missed_failures"] == 1
    assert result["precision"] is None
