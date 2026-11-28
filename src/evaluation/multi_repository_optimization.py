import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.optimization.candidates import prepare_candidates
from src.optimization.objective import create_problem
from src.optimization.greedy import solve_greedy
from src.optimization.ortools_solver import solve_ortools

from src.evaluation.heldout_evaluation import (
    select_baseline,
    evaluate_run,
    summarize_results,
)


BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    BASE_DIR
    / "results"
    / "multi_repository"
    / "combined"
    / "training"
    / "combined_test_predictions.csv"
)

OUTPUT_DIR = (
    BASE_DIR
    / "results"
    / "multi_repository"
    / "optimization"
)

PROJECTS = ["karaf", "hbase"]

BUDGETS = [60, 120, 300, 600]

ALGORITHMS = [
    "random",
    "shortest_first",
    "historical_risk",
    "ml_risk",
    "greedy",
    "ortools_cp_sat",
]

MAX_CANDIDATES = 200

REDUNDANCY_PENALTY = 0.1

RANDOM_SEED = 42

SOLVER_TIME_LIMIT = 5

MAX_WORKERS = 2

EXPECTED_ROWS = 196729

EXPECTED_FAILURES = 108

REQUIRED_COLUMNS = [
    "project",
    "run_id",
    "test_id",
    "failed",
    "duration_seconds",
    "estimated_duration_seconds",
    "failure_score",
    "smoothed_failure_rate",
]


def validate_predictions(dataframe):
    missing = set(REQUIRED_COLUMNS).difference(
        dataframe.columns
    )

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    if dataframe.empty:
        raise ValueError("Empty predictions")

    if dataframe[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("Missing prediction values")

    if dataframe.duplicated(
        ["project", "run_id", "test_id"]
    ).any():
        raise ValueError("Duplicate executions")

    if not dataframe["failed"].isin([0, 1]).all():
        raise ValueError("Invalid failure labels")

    for column in [
        "duration_seconds",
        "estimated_duration_seconds",
        "failure_score",
        "smoothed_failure_rate",
    ]:
        if not np.isfinite(dataframe[column]).all():
            raise ValueError(
                f"Non-finite values in {column}"
            )

    for column in [
        "duration_seconds",
        "estimated_duration_seconds",
    ]:
        if dataframe[column].lt(0).any():
            raise ValueError(
                f"Negative values in {column}"
            )

    for column in [
        "failure_score",
        "smoothed_failure_rate",
    ]:
        if not dataframe[column].between(0, 1).all():
            raise ValueError(
                f"Invalid scores in {column}"
            )

    return dataframe


def load_predictions():
    dataframe = pd.read_csv(INPUT_FILE)

    dataframe = validate_predictions(dataframe)

    if len(dataframe) != EXPECTED_ROWS:
        raise ValueError("Unexpected execution count")

    if int(dataframe["failed"].sum()) != EXPECTED_FAILURES:
        raise ValueError("Unexpected failure count")

    if set(dataframe["project"].unique()) != set(PROJECTS):
        raise ValueError("Unexpected repositories")

    dataframe["estimated_duration_seconds"] = (
        dataframe["estimated_duration_seconds"]
        .clip(lower=0.1)
    )

    return dataframe


def select_tests(
    candidates,
    algorithm,
    budget,
    seed,
):
    if algorithm in [
        "random",
        "shortest_first",
        "historical_risk",
        "ml_risk",
    ]:
        return select_baseline(
            candidates,
            algorithm,
            budget,
            seed,
        )

    problem = create_problem(
        candidates,
        budget=budget,
        redundancy_penalty=REDUNDANCY_PENALTY,
    )

    if algorithm == "greedy":
        _, result, _ = solve_greedy(problem)

        return result["selected_tests"]

    if algorithm == "ortools_cp_sat":
        _, result = solve_ortools(
            problem,
            time_limit=SOLVER_TIME_LIMIT,
            workers=MAX_WORKERS,
        )

        return result["selected_tests"]

    raise ValueError(
        f"Unknown algorithm: {algorithm}"
    )


def prepare_run_candidates(dataframe, run_id):
    candidates = prepare_candidates(
        dataframe,
        run_id,
        max_candidates=MAX_CANDIDATES,
    )

    extra_columns = [
        column
        for column in [
            "failed",
            "duration_seconds",
            "smoothed_failure_rate",
        ]
        if column not in candidates.columns
    ]

    if extra_columns:
        candidates = candidates.merge(
            dataframe[
                ["test_id"] + extra_columns
            ],
            on="test_id",
            how="left",
            validate="one_to_one",
        )

    if candidates.empty:
        raise ValueError("Empty candidate set")

    return candidates


def run_experiments(dataframe):
    records = []

    total_runs = dataframe.groupby(
        ["project", "run_id"]
    ).ngroups

    completed = 0

    for (project, run_id), group in dataframe.groupby(
        ["project", "run_id"],
        sort=True,
    ):
        group = group.reset_index(drop=True)

        candidates = prepare_run_candidates(
            group,
            run_id,
        )

        for budget in BUDGETS:
            for algorithm in ALGORITHMS:
                started = time.perf_counter()

                selected_ids = select_tests(
                    candidates,
                    algorithm,
                    budget,
                    RANDOM_SEED + completed,
                )

                solver_seconds = (
                    time.perf_counter() - started
                )

                metrics = evaluate_run(
                    group,
                    candidates,
                    selected_ids,
                    budget,
                )

                records.append({
                    "project": project,
                    "run_id": run_id,
                    "algorithm": algorithm,
                    "budget_seconds": budget,
                    "solver_seconds": solver_seconds,
                    **metrics,
                })

        completed += 1

        print(
            f"[{completed}/{total_runs}] "
            f"{project} | {run_id}",
            flush=True,
        )

    return pd.DataFrame(records)


def summarize_by_repository(experiments):
    records = []

    for project, group in experiments.groupby(
        "project"
    ):
        summary = summarize_results(group)

        summary = pd.DataFrame(summary)

        summary.insert(
            0,
            "project",
            project,
        )

        records.append(summary)

    return pd.concat(
        records,
        ignore_index=True,
    )


def main():
    started = time.perf_counter()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 70)
    print("QUANTCI MULTI-REPOSITORY OPTIMIZATION")
    print("=" * 70)

    dataframe = load_predictions()

    print(
        f"Executions: {len(dataframe):,}"
    )

    print(
        f"Failures: {int(dataframe['failed'].sum())}"
    )

    print(
        "Runs:",
        dataframe.groupby(
            ["project", "run_id"]
        ).ngroups,
    )

    experiments = run_experiments(
        dataframe
    )

    experiments.to_csv(
        OUTPUT_DIR / "optimization_runs.csv",
        index=False,
    )

    summary = summarize_by_repository(
        experiments
    )

    summary.to_csv(
        OUTPUT_DIR / "optimization_summary.csv",
        index=False,
    )

    pooled = pd.DataFrame(
        summarize_results(experiments)
    )

    pooled.to_csv(
        OUTPUT_DIR / "pooled_summary.csv",
        index=False,
    )

    report = {
        "projects": PROJECTS,
        "partition": "global_test",
        "test_rows": len(dataframe),
        "test_failures": int(
            dataframe["failed"].sum()
        ),
        "test_runs": int(
            dataframe.groupby(
                ["project", "run_id"]
            ).ngroups
        ),
        "algorithms": ALGORITHMS,
        "budgets_seconds": BUDGETS,
        "maximum_candidates": MAX_CANDIDATES,
        "redundancy_penalty": REDUNDANCY_PENALTY,
        "total_experiments": len(experiments),
        "model_retrained": False,
        "candidate_policy": "shared_ml_risk_shortlist",
        "candidate_roster": "retrospectively_observed",
        "runtime_measurement": "cumulative_serial_test_duration",
        "duration_constraint": "historical_estimated_duration",
        "random_repetitions_per_run": 1,
        "repository_results": json.loads(
            summary.to_json(orient="records")
        ),
        "pooled_results": json.loads(
            pooled.to_json(orient="records")
        ),
        "elapsed_seconds": (
            time.perf_counter() - started
        ),
    }

    (
        OUTPUT_DIR / "optimization_report.json"
    ).write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\nRepository Summary\n")

    print(summary.to_string(index=False))

    print("\nPooled Summary\n")

    print(pooled.to_string(index=False))

    print(
        "\nTotal experiments:",
        len(experiments),
    )

    print(
        "\nMULTI-REPOSITORY OPTIMIZATION COMPLETED"
    )


if __name__ == "__main__":
    main()