import pytest

from backend.app.history.run_budget_metrics import (
    evaluate_per_run_budget,
    expected_detected_at_budget,
)


def test_expected_detection_with_tied_scores():
    predictions = [
        (0.5, 1),
        (0.5, 0),
        (0.5, 0),
        (0.5, 0),
    ]

    result = expected_detected_at_budget(predictions, 0.25)

    assert result["selected"] == 1
    assert result["expected_detected_failures"] == pytest.approx(0.25)


def test_per_run_selection():
    records = [
        ("run1", 0.9, 1),
        ("run1", 0.1, 0),
        ("run2", 0.8, 1),
        ("run2", 0.2, 0),
    ]

    result = evaluate_per_run_budget(records, (0.5,))

    assert result["0.5"]["selected_tests"] == 2
    assert result["0.5"]["expected_detected_failures"] == 2
    assert result["0.5"]["expected_recall"] == 1.0


def test_empty_records():
    result = evaluate_per_run_budget([], (0.10,))

    assert result["0.1"]["expected_recall"] is None
    assert result["0.1"]["run_count"] == 0


def test_invalid_budget():
    with pytest.raises(ValueError):
        expected_detected_at_budget([(0.5, 1)], 0)
