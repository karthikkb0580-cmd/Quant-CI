import pytest

from backend.app.history.failure_baseline import HistoricalFailureBaseline


def test_unseen_test_probability():
    model = HistoricalFailureBaseline()

    assert model.predict("activemq", "test_a") == 0.5


def test_probability_increases_after_failure():
    model = HistoricalFailureBaseline()

    before = model.predict("activemq", "test_a")

    model.update("activemq", "test_a", 1)

    after = model.predict("activemq", "test_a")

    assert after > before


def test_probability_decreases_after_success():
    model = HistoricalFailureBaseline()

    before = model.predict("activemq", "test_a")

    model.update("activemq", "test_a", 0)

    after = model.predict("activemq", "test_a")

    assert after < before


def test_repository_isolation():
    model = HistoricalFailureBaseline()

    model.update("activemq", "test_a", 1)

    assert model.predict("activemq", "test_a") != model.predict(
        "hbase", "test_a"
    )


def test_invalid_outcome():
    model = HistoricalFailureBaseline()

    with pytest.raises(ValueError):
        model.update("activemq", "test_a", 2)


def test_invalid_smoothing():
    with pytest.raises(ValueError):
        HistoricalFailureBaseline(smoothing=0)


def test_batch_predictions():
    model = HistoricalFailureBaseline()

    predictions = model.predict_batch(
        "activemq",
        ["test_a", "test_b"],
    )

    assert len(predictions) == 2
    assert all(
        0 <= probability <= 1
        for probability in predictions.values()
    )
