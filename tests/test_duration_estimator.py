import pytest
import pandas as pd

from src.features.duration_estimator import DurationEstimator


def test_unknown_duration_is_explicit():
    estimator = DurationEstimator()

    result = estimator.estimate(
        "TestA",
        pd.Timestamp("2023-01-01", tz="UTC"),
    )

    assert result.seconds is None
    assert result.source == "unavailable"
    assert result.observations == 0
    assert not result.available


def test_test_history_median():
    estimator = DurationEstimator()

    estimator.observe(
        "TestA",
        12.0,
        pd.Timestamp("2023-01-01", tz="UTC"),
    )

    estimator.observe(
        "TestA",
        24.0,
        pd.Timestamp("2023-01-02", tz="UTC"),
    )

    result = estimator.estimate(
        "TestA",
        pd.Timestamp("2023-01-03", tz="UTC"),
    )

    assert result.seconds == 18.0
    assert result.source == "test_history_median"
    assert result.observations == 2


def test_unseen_test_uses_completed_history():
    estimator = DurationEstimator()

    estimator.observe(
        "TestA",
        18.0,
        pd.Timestamp("2023-01-01", tz="UTC"),
    )

    result = estimator.estimate(
        "TestB",
        pd.Timestamp("2023-01-02", tz="UTC"),
    )

    assert result.seconds == 18.0
    assert result.source == "completed_history_median"


def test_future_observation_not_allowed():
    estimator = DurationEstimator()

    estimator.observe(
        "TestA",
        18.0,
        pd.Timestamp("2023-01-03", tz="UTC"),
    )

    with pytest.raises(ValueError):
        estimator.estimate(
            "TestA",
            pd.Timestamp("2023-01-02", tz="UTC"),
        )


def test_same_timestamp_is_not_available():
    estimator = DurationEstimator()

    estimator.observe(
        "TestA",
        18.0,
        pd.Timestamp("2023-01-03", tz="UTC"),
    )

    with pytest.raises(ValueError):
        estimator.estimate(
            "TestA",
            pd.Timestamp("2023-01-03", tz="UTC"),
        )


def test_out_of_order_observation_rejected():
    estimator = DurationEstimator()

    estimator.observe(
        "TestA",
        18.0,
        pd.Timestamp("2023-01-03", tz="UTC"),
    )

    with pytest.raises(ValueError):
        estimator.observe(
            "TestB",
            20.0,
            pd.Timestamp("2023-01-02", tz="UTC"),
        )


@pytest.mark.parametrize(
    "duration",
    [0, -1, float("nan"), float("inf")],
)
def test_invalid_duration_rejected(duration):
    estimator = DurationEstimator()

    with pytest.raises(ValueError):
        estimator.observe(
            "TestA",
            duration,
            pd.Timestamp("2023-01-01", tz="UTC"),
        )
