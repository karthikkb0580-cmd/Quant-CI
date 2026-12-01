import pytest

from backend.app.history.ml_baseline import HistoricalMLModel


def test_features_for_unseen_test():
    model = HistoricalMLModel()

    features = model.features("repo", "test_a")

    assert len(features) == 4
    assert features[0] == 0
    assert features[1] == 0
    assert features[2] == 0.5
    assert features[3] == 0


def test_history_updates():
    model = HistoricalMLModel()

    model.update("repo", "test_a", 1, 5.0)

    features = model.features("repo", "test_a")

    assert features[0] > 0
    assert features[1] > 0
    assert features[2] > 0.5


def test_predict_before_training():
    model = HistoricalMLModel()

    with pytest.raises(RuntimeError):
        model.predict("repo", "test_a")


def test_fit_requires_two_classes():
    model = HistoricalMLModel()

    with pytest.raises(ValueError):
        model.fit([[0, 0, 0, 0]], [0])
