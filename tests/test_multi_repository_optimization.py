import numpy as np
import pandas as pd
import pytest

from src.evaluation.multi_repository_optimization import (
    validate_predictions,
    prepare_run_candidates,
    select_tests,
    ALGORITHMS,
    BUDGETS,
    MAX_CANDIDATES,
)


@pytest.fixture
def sample():
    return pd.DataFrame({
        "project": ["karaf"] * 5,
        "run_id": ["run1"] * 5,
        "test_id": [
            "TestA",
            "TestB",
            "TestC",
            "TestD",
            "TestE",
        ],
        "failed": [1, 0, 1, 0, 0],
        "duration_seconds": [
            10.0, 20.0, 15.0, 30.0, 5.0
        ],
        "estimated_duration_seconds": [
            10.0, 20.0, 15.0, 30.0, 5.0
        ],
        "failure_score": [
            0.9, 0.2, 0.8, 0.1, 0.3
        ],
        "smoothed_failure_rate": [
            0.5, 0.1, 0.4, 0.05, 0.2
        ],
    })


def test_valid_predictions(sample):
    assert len(
        validate_predictions(sample)
    ) == 5


def test_empty_predictions(sample):
    with pytest.raises(ValueError):
        validate_predictions(
            sample.iloc[:0]
        )


def test_missing_column(sample):
    with pytest.raises(ValueError):
        validate_predictions(
            sample.drop(columns=["failed"])
        )


def test_duplicate_predictions(sample):
    dataframe = pd.concat([
        sample,
        sample.iloc[[0]],
    ])

    with pytest.raises(ValueError):
        validate_predictions(dataframe)


def test_invalid_failure_label(sample):
    sample.loc[0, "failed"] = 2

    with pytest.raises(ValueError):
        validate_predictions(sample)


def test_negative_duration(sample):
    sample.loc[0, "duration_seconds"] = -1

    with pytest.raises(ValueError):
        validate_predictions(sample)


def test_invalid_score(sample):
    sample.loc[0, "failure_score"] = 1.5

    with pytest.raises(ValueError):
        validate_predictions(sample)


def test_missing_score(sample):
    sample.loc[0, "failure_score"] = np.nan

    with pytest.raises(ValueError):
        validate_predictions(sample)


def test_infinite_duration(sample):
    sample.loc[0, "duration_seconds"] = np.inf

    with pytest.raises(ValueError):
        validate_predictions(sample)


def test_candidate_preparation(sample):
    candidates = prepare_run_candidates(
        sample,
        "run1",
    )

    assert len(candidates) == 5

    assert "failed" in candidates.columns

    assert "duration_seconds" in candidates.columns


def test_algorithm_count():
    assert len(ALGORITHMS) == 6


def test_budget_count():
    assert len(BUDGETS) == 4


def test_candidate_limit():
    assert MAX_CANDIDATES == 200


@pytest.mark.parametrize(
    "algorithm",
    ALGORITHMS,
)
def test_algorithm_feasibility(
    sample,
    algorithm,
):
    candidates = prepare_run_candidates(
        sample,
        "run1",
    )

    selected = select_tests(
        candidates,
        algorithm,
        25,
        42,
    )

    selected = list(selected)

    assert len(selected) == len(set(selected))

    assert set(selected).issubset(
        set(candidates["test_id"])
    )

    duration = candidates.loc[
        candidates["test_id"].isin(selected),
        "estimated_duration_seconds",
    ].sum()

    assert duration <= 25.000001


def test_unknown_algorithm(sample):
    candidates = prepare_run_candidates(
        sample,
        "run1",
    )

    with pytest.raises(ValueError):
        select_tests(
            candidates,
            "unknown",
            25,
            42,
        )