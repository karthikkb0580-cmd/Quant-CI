import pandas as pd

from src.features.completion_aware_duration import (
    CompletedExecution,
    CompletionAwareDurationEstimator,
)


def timestamp(day, hour=0):
    return pd.Timestamp(
        f"2023-01-{day:02d} {hour:02d}:00:00",
        tz="UTC",
    )


def test_cold_start_unknown():
    estimator = CompletionAwareDurationEstimator()

    result = estimator.estimate(
        "TestA",
        timestamp(1),
    )

    assert result.seconds is None
    assert result.source == "unavailable"


def test_completed_build_becomes_available():
    estimator = CompletionAwareDurationEstimator()

    estimator.schedule_build(
        timestamp(1, 2),
        [CompletedExecution("TestA", 15.0)],
    )

    before = estimator.estimate(
        "TestA",
        timestamp(1, 1),
    )

    after = estimator.estimate(
        "TestA",
        timestamp(1, 3),
    )

    assert before.seconds is None
    assert after.seconds == 15.0


def test_running_build_is_not_visible():
    estimator = CompletionAwareDurationEstimator()

    estimator.schedule_build(
        timestamp(1, 5),
        [CompletedExecution("TestA", 20.0)],
    )

    result = estimator.estimate(
        "TestA",
        timestamp(1, 3),
    )

    assert result.seconds is None


def test_same_timestamp_isolation():
    estimator = CompletionAwareDurationEstimator()

    estimator.schedule_build(
        timestamp(1, 3),
        [CompletedExecution("TestA", 20.0)],
    )

    result = estimator.estimate(
        "TestA",
        timestamp(1, 3),
    )

    assert result.seconds is None


def test_overlapping_builds():
    estimator = CompletionAwareDurationEstimator()

    estimator.schedule_build(
        timestamp(1, 8),
        [CompletedExecution("TestA", 100.0)],
    )

    estimator.schedule_build(
        timestamp(1, 4),
        [CompletedExecution("TestA", 10.0)],
    )

    middle = estimator.estimate(
        "TestA",
        timestamp(1, 5),
    )

    final = estimator.estimate(
        "TestA",
        timestamp(1, 9),
    )

    assert middle.seconds == 10.0
    assert final.seconds == 55.0


def test_repository_fallback():
    estimator = CompletionAwareDurationEstimator()

    estimator.schedule_build(
        timestamp(1, 2),
        [CompletedExecution("TestA", 30.0)],
    )

    result = estimator.estimate(
        "TestB",
        timestamp(1, 3),
    )

    assert result.seconds == 30.0
    assert result.source == "completed_history_median"


def test_backward_prediction_rejected():
    import pytest

    estimator = CompletionAwareDurationEstimator()

    estimator.estimate("TestA", timestamp(1, 5))

    with pytest.raises(ValueError):
        estimator.estimate("TestA", timestamp(1, 4))


def test_completion_before_start_rejected():
    import pytest

    estimator = CompletionAwareDurationEstimator()

    with pytest.raises(ValueError):
        estimator.schedule_build(
            timestamp(1, 2),
            [CompletedExecution("TestA", 10.0)],
            start_timestamp=timestamp(1, 3),
        )


def test_invalid_duration_rejected_at_schedule():
    import pytest

    estimator = CompletionAwareDurationEstimator()

    with pytest.raises(ValueError):
        estimator.schedule_build(
            timestamp(1, 2),
            [CompletedExecution("TestA", -10.0)],
        )


def test_completed_build_cannot_be_scheduled_retroactively():
    import pytest

    estimator = CompletionAwareDurationEstimator()

    estimator.estimate("TestA", timestamp(1, 5))

    with pytest.raises(ValueError):
        estimator.schedule_build(
            timestamp(1, 3),
            [CompletedExecution("TestA", 10.0)],
        )
