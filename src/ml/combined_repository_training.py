import gc
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from scipy import sparse

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    average_precision_score,
    roc_auc_score,
    brier_score_loss,
)


BASE_DIR = Path(__file__).resolve().parents[2]

MATRIX_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "multi_repository"
    / "global_matrices"
)

MODEL_DIR = (
    BASE_DIR
    / "models"
    / "multi_repository"
    / "combined"
)

OUTPUT_DIR = (
    BASE_DIR
    / "results"
    / "multi_repository"
    / "combined"
    / "training"
)

PROJECTS = ["karaf", "hbase"]

RANDOM_SEED = 42

MAX_WORKERS = 2

EXPECTED_COUNTS = {
    "train": (356797, 449),
    "validation": (120251, 88),
    "test": (196729, 108),
}

REQUIRED_CONTEXT = [
    "project",
    "run_id",
    "build_key",
    "timestamp",
    "test_id",
    "failed",
    "historical_failure_rate",
    "smoothed_failure_rate",
]

CONFIGURATIONS = [
    {
        "name": "lr_c01_balanced",
        "algorithm": "logistic_regression",
        "parameters": {
            "C": 0.1,
            "class_weight": "balanced",
        },
    },
    {
        "name": "lr_c10_balanced",
        "algorithm": "logistic_regression",
        "parameters": {
            "C": 10.0,
            "class_weight": "balanced",
        },
    },
    {
        "name": "rf_100_depth8",
        "algorithm": "random_forest",
        "parameters": {
            "n_estimators": 100,
            "max_depth": 8,
            "min_samples_leaf": 5,
            "class_weight": "balanced",
        },
    },
    {
        "name": "rf_150_depth16",
        "algorithm": "random_forest",
        "parameters": {
            "n_estimators": 150,
            "max_depth": 16,
            "min_samples_leaf": 5,
            "class_weight": None,
        },
    },
]


def safe_divide(numerator, denominator):
    if denominator == 0:
        return 0.0

    return float(numerator / denominator)


def validate_partition(
    matrix,
    labels,
    context,
):
    if not sparse.issparse(matrix):
        raise ValueError("Expected sparse matrix")

    if matrix.shape[0] != len(labels):
        raise ValueError("Matrix-label mismatch")

    if len(context) != len(labels):
        raise ValueError("Context-label mismatch")

    if len(labels) == 0:
        raise ValueError("Empty partition")

    if labels.ndim != 1:
        raise ValueError("Labels must be one-dimensional")

    if not np.isin(labels, [0, 1]).all():
        raise ValueError("Invalid labels")

    if not np.isfinite(matrix.data).all():
        raise ValueError("Invalid matrix values")

    missing = set(REQUIRED_CONTEXT).difference(
        context.columns
    )

    if missing:
        raise ValueError(
            f"Missing context columns: {sorted(missing)}"
        )

    if context[REQUIRED_CONTEXT].isna().any().any():
        raise ValueError("Missing context values")

    if not np.array_equal(
        labels,
        context["failed"].to_numpy(),
    ):
        raise ValueError("Label alignment mismatch")

    if context.duplicated(
        ["project", "run_id", "test_id"]
    ).any():
        raise ValueError("Duplicate test executions")

    if set(context["project"].unique()) != set(PROJECTS):
        raise ValueError("Unexpected repository coverage")

    for project in PROJECTS:
        project_labels = labels[
            context["project"].eq(project).to_numpy()
        ]

        if len(np.unique(project_labels)) != 2:
            raise ValueError(
                f"Missing classes for {project}"
            )

    return True


def load_partition(partition):
    matrix = sparse.load_npz(
        MATRIX_DIR / f"X_{partition}.npz"
    ).tocsr().astype(np.float32, copy=False)

    labels = np.load(
        MATRIX_DIR / f"y_{partition}.npy",
        allow_pickle=False,
    )

    context = pd.read_csv(
        MATRIX_DIR / f"{partition}_context.csv"
    )

    validate_partition(
        matrix,
        labels,
        context,
    )

    expected_rows, expected_failures = (
        EXPECTED_COUNTS[partition]
    )

    if len(labels) != expected_rows:
        raise ValueError(
            f"Unexpected {partition} row count"
        )

    if int(labels.sum()) != expected_failures:
        raise ValueError(
            f"Unexpected {partition} failure count"
        )

    return matrix, labels, context


def validate_scores(labels, scores):
    labels = np.asarray(labels)
    scores = np.asarray(scores)

    if labels.ndim != 1 or scores.ndim != 1:
        raise ValueError("Expected one-dimensional arrays")

    if len(labels) != len(scores):
        raise ValueError("Score-label mismatch")

    if len(labels) == 0:
        raise ValueError("Empty scores")

    if not np.isin(labels, [0, 1]).all():
        raise ValueError("Invalid labels")

    if not np.isfinite(scores).all():
        raise ValueError("Invalid scores")

    if np.any(scores < 0) or np.any(scores > 1):
        raise ValueError("Scores outside valid range")

    return labels, scores


def ranking_metrics(
    labels,
    scores,
    context,
    fraction,
):
    labels, scores = validate_scores(
        labels,
        scores,
    )

    if not 0 < fraction <= 1:
        raise ValueError("Invalid selection fraction")

    if len(context) != len(labels):
        raise ValueError("Context length mismatch")

    dataframe = context[
        ["project", "run_id", "test_id"]
    ].reset_index(drop=True).copy()

    dataframe["failed"] = labels
    dataframe["score"] = scores

    selected_tests = 0
    detected_failures = 0
    failure_runs = 0
    detected_failure_runs = 0

    for _, group in dataframe.groupby(
        ["project", "run_id"],
        sort=False,
    ):
        count = max(
            1,
            int(np.ceil(len(group) * fraction)),
        )

        ranked = group.sort_values(
            ["score", "test_id"],
            ascending=[False, True],
        )

        selected = ranked.head(count)

        selected_tests += len(selected)

        detected = int(
            selected["failed"].sum()
        )

        detected_failures += detected

        if group["failed"].sum() > 0:
            failure_runs += 1

            if detected > 0:
                detected_failure_runs += 1

    total_failures = int(labels.sum())

    return {
        "fraction": float(fraction),
        "total_tests": len(labels),
        "selected_tests": selected_tests,
        "total_failures": total_failures,
        "detected_failures": detected_failures,
        "recall": safe_divide(
            detected_failures,
            total_failures,
        ),
        "precision": safe_divide(
            detected_failures,
            selected_tests,
        ),
        "failure_runs": failure_runs,
        "detected_failure_runs": detected_failure_runs,
        "failure_run_detection_rate": safe_divide(
            detected_failure_runs,
            failure_runs,
        ),
    }


def evaluate_scores(
    labels,
    scores,
    context,
):
    labels, scores = validate_scores(
        labels,
        scores,
    )

    if len(np.unique(labels)) != 2:
        raise ValueError("Both classes are required")

    return {
        "rows": len(labels),
        "failures": int(labels.sum()),
        "average_precision": float(
            average_precision_score(labels, scores)
        ),
        "roc_auc": float(
            roc_auc_score(labels, scores)
        ),
        "brier_score": float(
            brier_score_loss(labels, scores)
        ),
        "mean_score": float(scores.mean()),
        "observed_failure_rate": float(labels.mean()),
        "top_10": ranking_metrics(
            labels,
            scores,
            context,
            0.10,
        ),
        "top_20": ranking_metrics(
            labels,
            scores,
            context,
            0.20,
        ),
        "top_50": ranking_metrics(
            labels,
            scores,
            context,
            0.50,
        ),
    }


def macro_average_precision(
    labels,
    scores,
    context,
):
    labels, scores = validate_scores(
        labels,
        scores,
    )

    values = []

    for project in PROJECTS:
        mask = context["project"].eq(
            project
        ).to_numpy()

        project_labels = labels[mask]

        if len(np.unique(project_labels)) != 2:
            raise ValueError(
                f"Missing classes for {project}"
            )

        values.append(
            average_precision_score(
                project_labels,
                scores[mask],
            )
        )

    return float(np.mean(values))


def evaluate_repositories(
    labels,
    scores,
    context,
):
    results = {}

    for project in PROJECTS:
        mask = context["project"].eq(
            project
        ).to_numpy()

        results[project] = evaluate_scores(
            labels[mask],
            scores[mask],
            context.loc[mask].reset_index(drop=True),
        )

    pooled = evaluate_scores(
        labels,
        scores,
        context,
    )

    return {
        "macro_average_precision": float(
            np.mean([
                result["average_precision"]
                for result in results.values()
            ])
        ),
        "macro_roc_auc": float(
            np.mean([
                result["roc_auc"]
                for result in results.values()
            ])
        ),
        "pooled": pooled,
        "repositories": results,
    }


def create_model(configuration):
    algorithm = configuration["algorithm"]

    parameters = configuration["parameters"].copy()

    if algorithm == "logistic_regression":
        return LogisticRegression(
            solver="liblinear",
            max_iter=1000,
            random_state=RANDOM_SEED,
            **parameters,
        )

    if algorithm == "random_forest":
        return RandomForestClassifier(
            random_state=RANDOM_SEED,
            n_jobs=MAX_WORKERS,
            **parameters,
        )

    raise ValueError(
        f"Unknown algorithm: {algorithm}"
    )


def baseline_scores(
    context,
    training_prevalence,
):
    if not 0 <= training_prevalence <= 1:
        raise ValueError("Invalid prevalence")

    return {
        "global_prevalence": np.full(
            len(context),
            training_prevalence,
            dtype=np.float64,
        ),
        "historical_failure_rate": context[
            "historical_failure_rate"
        ].to_numpy(dtype=np.float64),
        "smoothed_historical_probability": context[
            "smoothed_failure_rate"
        ].to_numpy(dtype=np.float64),
    }


def select_best_model(records):
    if not records:
        raise ValueError("No model configurations")

    ordered = sorted(
        records,
        key=lambda record: (
            -record["macro_average_precision"],
            record["name"],
        ),
    )

    return ordered[0]


def train_models(
    X_train,
    y_train,
    X_validation,
    y_validation,
    validation_context,
):
    records = []

    for configuration in CONFIGURATIONS:
        name = configuration["name"]

        print(
            f"\nTraining {name}",
            flush=True,
        )

        model = create_model(
            configuration
        )

        started = time.perf_counter()

        model.fit(
            X_train,
            y_train,
        )

        training_seconds = (
            time.perf_counter() - started
        )

        started = time.perf_counter()

        scores = model.predict_proba(
            X_validation
        )[:, 1]

        prediction_seconds = (
            time.perf_counter() - started
        )

        metrics = evaluate_repositories(
            y_validation,
            scores,
            validation_context,
        )

        joblib.dump(
            model,
            MODEL_DIR / f"{name}.joblib",
            compress=3,
        )

        record = {
            "name": name,
            "algorithm": configuration["algorithm"],
            "parameters": configuration["parameters"],
            "macro_average_precision": metrics[
                "macro_average_precision"
            ],
            "macro_roc_auc": metrics[
                "macro_roc_auc"
            ],
            "training_seconds": training_seconds,
            "prediction_seconds": prediction_seconds,
            "metrics": metrics,
        }

        records.append(record)

        print(
            json.dumps(
                {
                    "name": name,
                    "macro_average_precision": record[
                        "macro_average_precision"
                    ],
                    "training_seconds": training_seconds,
                },
                indent=4,
            ),
            flush=True,
        )

        del model
        del scores

        gc.collect()

    return records


def flatten_results(
    method,
    metrics,
    partition,
):
    records = []

    for project, result in metrics[
        "repositories"
    ].items():
        records.append({
            "partition": partition,
            "method": method,
            "repository": project,
            "rows": result["rows"],
            "failures": result["failures"],
            "average_precision": result[
                "average_precision"
            ],
            "roc_auc": result["roc_auc"],
            "brier_score": result["brier_score"],
            "recall_at_10": result["top_10"]["recall"],
            "recall_at_20": result["top_20"]["recall"],
            "recall_at_50": result["top_50"]["recall"],
            "detected_failures_at_10": result[
                "top_10"
            ]["detected_failures"],
            "failure_run_detection_at_10": result[
                "top_10"
            ]["failure_run_detection_rate"],
        })

    return records


def main():
    started = time.perf_counter()

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 70)
    print("QUANTCI COMBINED REPOSITORY TRAINING")
    print("=" * 70)

    X_train, y_train, train_context = load_partition(
        "train"
    )

    X_validation, y_validation, validation_context = (
        load_partition("validation")
    )

    if X_train.shape[1] != X_validation.shape[1]:
        raise ValueError("Feature dimension mismatch")

    training_prevalence = float(
        y_train.mean()
    )

    print(
        f"Training executions: {len(y_train):,}"
    )

    print(
        f"Validation executions: {len(y_validation):,}"
    )

    print(
        f"Features: {X_train.shape[1]}"
    )

    records = train_models(
        X_train,
        y_train,
        X_validation,
        y_validation,
        validation_context,
    )

    selected = select_best_model(
        records
    )

    selected_name = selected["name"]

    print(
        f"\nSelected model: {selected_name}"
    )

    print(
        "Validation macro AP:",
        selected["macro_average_precision"],
    )

    validation_results = {
        record["name"]: record["metrics"]
        for record in records
    }

    for name, scores in baseline_scores(
        validation_context,
        training_prevalence,
    ).items():
        validation_results[name] = (
            evaluate_repositories(
                y_validation,
                scores,
                validation_context,
            )
        )

    validation_summary = pd.DataFrame([
        {
            "method": name,
            "macro_average_precision": metrics[
                "macro_average_precision"
            ],
            "macro_roc_auc": metrics[
                "macro_roc_auc"
            ],
        }
        for name, metrics in validation_results.items()
    ]).sort_values(
        "macro_average_precision",
        ascending=False,
    )

    validation_summary.to_csv(
        OUTPUT_DIR / "validation_summary.csv",
        index=False,
    )

    (
        OUTPUT_DIR / "model_selection.json"
    ).write_text(
        json.dumps(
            {
                "selected_model": selected_name,
                "selection_partition": "validation",
                "selection_metric": "macro_average_precision",
                "validation_macro_ap": selected[
                    "macro_average_precision"
                ],
                "parameters": selected["parameters"],
            },
            indent=4,
        ),
        encoding="utf-8",
    )

    feature_count = X_train.shape[1]

    del X_train
    del y_train
    del train_context
    del X_validation
    del y_validation
    del validation_context

    gc.collect()

    X_test, y_test, test_context = load_partition(
        "test"
    )

    if X_test.shape[1] != feature_count:
        raise ValueError("Test feature dimension mismatch")

    model = joblib.load(
        MODEL_DIR / f"{selected_name}.joblib"
    )

    if model.n_features_in_ != feature_count:
        raise ValueError("Model feature mismatch")

    if list(model.classes_) != [0, 1]:
        raise ValueError("Unexpected model classes")

    started_prediction = time.perf_counter()

    selected_scores = model.predict_proba(
        X_test
    )[:, 1]

    prediction_seconds = (
        time.perf_counter() - started_prediction
    )

    test_scores = baseline_scores(
        test_context,
        training_prevalence,
    )

    test_scores["selected_combined_model"] = (
        selected_scores
    )

    test_results = {}

    summary_records = []

    predictions = test_context.copy()

    for name, scores in test_scores.items():
        metrics = evaluate_repositories(
            y_test,
            scores,
            test_context,
        )

        test_results[name] = metrics

        summary_records.extend(
            flatten_results(
                name,
                metrics,
                "test",
            )
        )

        predictions[f"score_{name}"] = scores

    predictions["failure_score"] = selected_scores

    predictions.to_csv(
        OUTPUT_DIR / "combined_test_predictions.csv",
        index=False,
    )

    test_summary = pd.DataFrame(
        summary_records
    )

    test_summary.to_csv(
        OUTPUT_DIR / "test_summary.csv",
        index=False,
    )

    joblib.dump(
        model,
        MODEL_DIR / "final_model.joblib",
        compress=3,
    )

    report = {
        "projects": PROJECTS,
        "training_rows": EXPECTED_COUNTS["train"][0],
        "training_failures": EXPECTED_COUNTS["train"][1],
        "validation_rows": EXPECTED_COUNTS["validation"][0],
        "validation_failures": EXPECTED_COUNTS["validation"][1],
        "test_rows": len(y_test),
        "test_failures": int(y_test.sum()),
        "feature_count": feature_count,
        "training_prevalence": training_prevalence,
        "configurations_trained": len(records),
        "selected_model": selected_name,
        "selected_parameters": selected["parameters"],
        "selection_partition": "validation",
        "selection_metric": "macro_average_precision",
        "selected_validation_macro_ap": selected[
            "macro_average_precision"
        ],
        "global_temporal_split": True,
        "shared_preprocessor": True,
        "model_retrained_after_selection": False,
        "probability_calibration": "not_performed",
        "evaluation_mode": "walk_forward",
        "validation_results": validation_results,
        "test_results": test_results,
        "training_configurations": records,
        "test_prediction_seconds": prediction_seconds,
        "elapsed_seconds": (
            time.perf_counter() - started
        ),
    }

    (
        OUTPUT_DIR / "combined_training_report.json"
    ).write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\nValidation Summary\n")

    print(
        validation_summary.to_string(index=False)
    )

    print("\nTest Summary\n")

    print(
        test_summary[
            [
                "method",
                "repository",
                "average_precision",
                "roc_auc",
                "recall_at_10",
                "recall_at_20",
            ]
        ].to_string(index=False)
    )

    print(
        "\nSelected model:",
        selected_name,
    )

    print(
        "Test macro AP:",
        test_results[
            "selected_combined_model"
        ]["macro_average_precision"],
    )

    print(
        "\nCOMBINED REPOSITORY TRAINING COMPLETED"
    )


if __name__ == "__main__":
    main()