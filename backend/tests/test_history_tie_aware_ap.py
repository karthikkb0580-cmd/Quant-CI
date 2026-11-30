import pytest

from backend.app.history.ranking_metrics import average_precision


def test_tied_scores_are_order_independent():
    first = [
        (0.9, 1),
        (0.9, 0),
        (0.5, 1),
        (0.5, 0),
    ]

    second = [
        (0.9, 0),
        (0.9, 1),
        (0.5, 0),
        (0.5, 1),
    ]

    assert average_precision(first) == pytest.approx(
        average_precision(second)
    )


def test_all_scores_tied():
    predictions = [
        (0.5, 1),
        (0.5, 0),
        (0.5, 0),
        (0.5, 0),
    ]

    assert average_precision(predictions) == pytest.approx(0.25)


def test_perfect_ranking_with_ties():
    predictions = [
        (0.9, 1),
        (0.9, 1),
        (0.2, 0),
        (0.2, 0),
    ]

    assert average_precision(predictions) == pytest.approx(1.0)


def test_all_positive_scores_tied():
    predictions = [
        (0.5, 1),
        (0.5, 1),
        (0.5, 1),
    ]

    assert average_precision(predictions) == pytest.approx(1.0)
