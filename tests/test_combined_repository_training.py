import numpy as np
import pandas as pd
import pytest
from scipy import sparse
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression

from src.ml.combined_repository_training import (
    CONFIGURATIONS,
    baseline_scores,
    create_model,
    evaluate_repositories,
    evaluate_scores,
    flatten_results,
    macro_average_precision,
    ranking_metrics,
    safe_divide,
    select_best_model,
    validate_partition,
    validate_scores,
)


@pytest.fixture
def sample():
    labels = np.array(
        [0, 1, 0, 1, 0, 1],
        dtype=np.int8,
    )

    scores = np.array(
        [
            0.1,
            0.9,
            0.2,
            0.8,
            0.3,
            0.7,
        ]
    )

    context = pd.DataFrame(
        {
            "project": [
                "karaf",
                "karaf",
                "karaf",
                "hbase",
                "hbase",
                "hbase",
            ],
            "run_id": [
                "k1",
                "k1",
                "k1",
                "h1",
                "h1",
                "h1",
            ],
            "build_key": [
                "kb1",
                "kb1",
                "kb1",
                "hb1",
                "hb1",
                "hb1",
            ],
            "timestamp": ["2023-01-01"] * 6,
            "test_id": [
                "A",
                "B",
                "C",
                "A",
                "B",
                "C",
            ],
            "failed": labels,
            "historical_failure_rate": scores,
            "smoothed_failure_rate": scores / 2,
        }
    )

    matrix = sparse.csr_matrix(
        np.ones(
            (6, 3),
            dtype=np.float32,
        )
    )

    return matrix, labels, scores, context


def test_safe_divide():
    assert safe_divide(4, 2) == 2.0


def test_zero_division():
    assert safe_divide(1, 0) == 0.0


def test_valid_partition(sample):
    matrix, labels, _, context = sample

    assert validate_partition(
        matrix,
        labels,
        context,
    )


def test_matrix_label_mismatch(sample):
    matrix, labels, _, context = sample

    with pytest.raises(ValueError):
        validate_partition(
            matrix[:2],
            labels,
            context,
        )


def test_context_label_mismatch(sample):
    matrix, labels, _, context = sample

    with pytest.raises(ValueError):
        validate_partition(
            matrix,
            labels,
            context.iloc[:2],
        )


def test_invalid_labels(sample):
    matrix, labels, _, context = sample

    labels = labels.copy()
    labels[0] = 2

    with pytest.raises(ValueError):
        validate_partition(
            matrix,
            labels,
            context,
        )


def test_label_alignment(sample):
    matrix, labels, _, context = sample

    context = context.copy()
    context.loc[0, "failed"] = 1

    with pytest.raises(ValueError):
        validate_partition(
            matrix,
            labels,
            context,
        )


def test_duplicate_execution(sample):
    matrix, labels, _, context = sample

    context = context.copy()
    context.loc[1, "test_id"] = "A"

    with pytest.raises(ValueError):
        validate_partition(
            matrix,
            labels,
            context,
        )


def test_invalid_scores(sample):
    _, labels, scores, _ = sample

    scores = scores.copy()
    scores[0] = 1.5

    with pytest.raises(ValueError):
        validate_scores(
            labels,
            scores,
        )


def test_nonfinite_scores(sample):
    _, labels, scores, _ = sample

    scores = scores.copy()
    scores[0] = np.nan

    with pytest.raises(ValueError):
        validate_scores(
            labels,
            scores,
        )


def test_score_length(sample):
    _, labels, scores, _ = sample

    with pytest.raises(ValueError):
        validate_scores(
            labels,
            scores[:2],
        )


def test_full_ranking(sample):
    _, labels, scores, context = sample

    result = ranking_metrics(
        labels,
        scores,
        context,
        1.0,
    )

    assert result["recall"] == 1.0
    assert result["selected_tests"] == 6


def test_top_ten(sample):
    _, labels, scores, context = sample

    result = ranking_metrics(
        labels,
        scores,
        context,
        0.10,
    )

    assert result["selected_tests"] == 2
    assert result["detected_failures"] == 2


def test_invalid_fraction(sample):
    _, labels, scores, context = sample

    with pytest.raises(ValueError):
        ranking_metrics(
            labels,
            scores,
            context,
            0,
        )


def test_perfect_average_precision(sample):
    _, labels, scores, context = sample

    result = evaluate_scores(
        labels,
        scores,
        context,
    )

    assert result["average_precision"] == 1.0


def test_perfect_roc_auc(sample):
    _, labels, scores, context = sample

    result = evaluate_scores(
        labels,
        scores,
        context,
    )

    assert result["roc_auc"] == 1.0


def test_macro_average_precision(sample):
    _, labels, scores, context = sample

    result = macro_average_precision(
        labels,
        scores,
        context,
    )

    assert result == 1.0


def test_repository_results(sample):
    _, labels, scores, context = sample

    result = evaluate_repositories(
        labels,
        scores,
        context,
    )

    assert set(result["repositories"]) == {
        "karaf",
        "hbase",
    }

    assert result["macro_average_precision"] == 1.0


def test_logistic_model():
    model = create_model(CONFIGURATIONS[0])

    assert isinstance(
        model,
        LogisticRegression,
    )


def test_random_forest_model():
    model = create_model(CONFIGURATIONS[2])

    assert isinstance(
        model,
        RandomForestClassifier,
    )


def test_unknown_model():
    with pytest.raises(ValueError):
        create_model(
            {
                "algorithm": "unknown",
                "parameters": {},
            }
        )


def test_baselines(sample):
    _, _, _, context = sample

    result = baseline_scores(
        context,
        0.01,
    )

    assert len(result) == 3

    assert np.allclose(
        result["global_prevalence"],
        0.01,
    )


def test_best_model_selection():
    records = [
        {
            "name": "first",
            "macro_average_precision": 0.1,
        },
        {
            "name": "second",
            "macro_average_precision": 0.2,
        },
    ]

    assert select_best_model(records)["name"] == "second"


def test_empty_model_selection():
    with pytest.raises(ValueError):
        select_best_model([])


def test_flatten_results(sample):
    _, labels, scores, context = sample

    metrics = evaluate_repositories(
        labels,
        scores,
        context,
    )

    records = flatten_results(
        "example",
        metrics,
        "test",
    )

    assert len(records) == 2

    assert all(record["average_precision"] == 1.0 for record in records)
