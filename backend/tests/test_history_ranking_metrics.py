import pytest

from backend.app.history.ranking_metrics import (
    average_precision,
    evaluate_ranking,
    recall_at_fraction,
    roc_auc,
)


def test_perfect_average_precision():
    predictions = [
        (0.9, 1),
        (0.8, 1),
        (0.2, 0),
        (0.1, 0),
    ]

    assert average_precision(predictions) == 1.0


def test_perfect_roc_auc():
    predictions = [
        (0.9, 1),
        (0.8, 1),
        (0.2, 0),
        (0.1, 0),
    ]

    assert roc_auc(predictions) == 1.0


def test_reversed_roc_auc():
    predictions = [
        (0.1, 1),
        (0.2, 1),
        (0.8, 0),
        (0.9, 0),
    ]

    assert roc_auc(predictions) == 0.0


def test_recall_at_half():
    predictions = [
        (0.9, 1),
        (0.8, 1),
        (0.2, 0),
        (0.1, 0),
    ]

    result = recall_at_fraction(predictions, 0.5)

    assert result["selected"] == 2
    assert result["detected_failures"] == 2
    assert result["recall"] == 1.0


def test_no_positive_labels():
    predictions = [(0.2, 0), (0.3, 0)]

    assert average_precision(predictions) is None
    assert roc_auc(predictions) is None


def test_evaluation_structure():
    predictions = [(0.9, 1), (0.1, 0)]

    result = evaluate_ranking(predictions)

    assert "average_precision" in result
    assert "roc_auc" in result
    assert "recall_at_10_percent" in result


def test_invalid_fraction():
    with pytest.raises(ValueError):
        recall_at_fraction([(0.5, 1)], 0)
