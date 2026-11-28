import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = (
    BASE_DIR
    / "results"
    / "multi_repository"
    / "optimization"
)

OUTPUT_DIR = (
    BASE_DIR
    / "results"
    / "multi_repository"
    / "research"
)

PLOT_DIR = OUTPUT_DIR / "plots"

ALGORITHM_NAMES = {
    "random": "Random",
    "shortest_first": "Shortest First",
    "historical_risk": "Historical Risk",
    "ml_risk": "ML Risk",
    "greedy": "Greedy",
    "ortools_cp_sat": "CP-SAT",
}

REQUIRED_COLUMNS = [
    "algorithm",
    "budget_seconds",
    "total_failures",
    "detected_failures",
    "failure_recall",
    "failure_run_detection_rate",
    "candidate_recall",
    "test_reduction",
    "actual_runtime_reduction",
    "actual_overrun_rate",
    "estimated_feasibility_rate",
    "mean_solver_seconds",
]


def load_results():
    pooled = pd.read_csv(
        INPUT_DIR / "pooled_summary.csv"
    )

    repositories = pd.read_csv(
        INPUT_DIR / "optimization_summary.csv"
    )

    for dataframe in [pooled, repositories]:
        missing = set(REQUIRED_COLUMNS).difference(
            dataframe.columns
        )

        if missing:
            raise ValueError(
                f"Missing columns: {sorted(missing)}"
            )

        if dataframe.empty:
            raise ValueError("Empty results")

        if dataframe[REQUIRED_COLUMNS].isna().any().any():
            raise ValueError("Missing result values")

    if len(pooled) != 24:
        raise ValueError("Unexpected pooled result count")

    if len(repositories) != 48:
        raise ValueError("Unexpected repository result count")

    if pooled.duplicated(
        ["algorithm", "budget_seconds"]
    ).any():
        raise ValueError("Duplicate pooled results")

    if repositories.duplicated(
        ["project", "algorithm", "budget_seconds"]
    ).any():
        raise ValueError("Duplicate repository results")

    return pooled, repositories


def save_figure(fig, filename):
    fig.tight_layout()

    fig.savefig(
        PLOT_DIR / filename,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)

    print(f"Generated: {filename}")


def plot_budget_metric(
    dataframe,
    column,
    title,
    ylabel,
    filename,
    percentage=True,
    logarithmic=False,
):
    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    for algorithm, group in dataframe.groupby(
        "algorithm"
    ):
        group = group.sort_values(
            "budget_seconds"
        )

        values = group[column].to_numpy()

        if percentage:
            values = values * 100

        ax.plot(
            group["budget_seconds"],
            values,
            marker="o",
            linewidth=2,
            label=ALGORITHM_NAMES.get(
                algorithm,
                algorithm,
            ),
        )

    ax.set_title(title)
    ax.set_xlabel("Estimated time budget (seconds)")
    ax.set_ylabel(ylabel)

    ax.set_xticks(
        sorted(dataframe["budget_seconds"].unique())
    )

    if percentage:
        ax.set_ylim(0, 105)

    if logarithmic:
        ax.set_yscale("log")

    ax.grid(
        True,
        alpha=0.25,
    )

    ax.legend()

    save_figure(
        fig,
        filename,
    )


def plot_tradeoff(dataframe):
    fig, ax = plt.subplots(
        figsize=(10, 7)
    )

    for algorithm, group in dataframe.groupby(
        "algorithm"
    ):
        ax.scatter(
            group["actual_runtime_reduction"] * 100,
            group["failure_recall"] * 100,
            s=75,
            label=ALGORITHM_NAMES.get(
                algorithm,
                algorithm,
            ),
        )

        for _, row in group.iterrows():
            ax.annotate(
                f"{int(row['budget_seconds'])}s",
                (
                    row["actual_runtime_reduction"] * 100,
                    row["failure_recall"] * 100,
                ),
                fontsize=7,
                xytext=(4, 4),
                textcoords="offset points",
            )

    ax.set_title(
        "Failure Recall vs Cumulative Runtime Reduction"
    )

    ax.set_xlabel(
        "Cumulative serial runtime reduction (%)"
    )

    ax.set_ylabel(
        "Failure recall (%)"
    )

    ax.grid(
        True,
        alpha=0.25,
    )

    ax.legend()

    save_figure(
        fig,
        "recall_runtime_tradeoff.png",
    )


def plot_repository_comparison(
    dataframe,
    budget=600,
):
    selected = dataframe[
        dataframe["budget_seconds"].eq(budget)
    ]

    pivot = selected.pivot(
        index="algorithm",
        columns="project",
        values="failure_recall",
    ) * 100

    pivot = pivot.reindex(
        list(ALGORITHM_NAMES)
    )

    pivot.index = [
        ALGORITHM_NAMES[name]
        for name in pivot.index
    ]

    ax = pivot.plot(
        kind="bar",
        figsize=(11, 6),
        width=0.75,
    )

    ax.set_title(
        f"Repository Failure Recall at {budget}s"
    )

    ax.set_xlabel("Algorithm")
    ax.set_ylabel("Failure recall (%)")
    ax.set_ylim(0, 105)

    ax.tick_params(
        axis="x",
        rotation=20,
    )

    ax.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        ax.get_figure(),
        "repository_comparison.png",
    )


def plot_candidate_recall(dataframe):
    values = dataframe.groupby(
        "project"
    )["candidate_recall"].first() * 100

    fig, ax = plt.subplots(
        figsize=(7, 5)
    )

    bars = ax.bar(
        values.index,
        values.to_numpy(),
    )

    ax.bar_label(
        bars,
        fmt="%.2f%%",
        padding=3,
    )

    ax.set_title(
        "Failure Coverage of ML Candidate Shortlist"
    )

    ax.set_ylabel(
        "Candidate recall (%)"
    )

    ax.set_ylim(0, 110)

    save_figure(
        fig,
        "candidate_recall.png",
    )


def find_pareto_front(dataframe):
    values = dataframe[
        [
            "failure_recall",
            "actual_runtime_reduction",
            "actual_overrun_rate",
        ]
    ].to_numpy(dtype=float, copy=True)

    values[:, 2] *= -1

    keep = np.ones(
        len(values),
        dtype=bool,
    )

    for index, point in enumerate(values):
        dominates = (
            np.all(values >= point, axis=1)
            & np.any(values > point, axis=1)
        )

        if dominates.any():
            keep[index] = False

    return dataframe.loc[keep].copy()


def create_report(pooled, repositories):
    pooled = pooled.copy()

    pooled["missed_failure_run_rate"] = (
        1 - pooled["failure_run_detection_rate"]
    )

    pooled["missed_failure_rate"] = (
        1 - pooled["failure_recall"]
    )

    best = pooled.sort_values(
        [
            "failure_recall",
            "actual_overrun_rate",
            "actual_runtime_reduction",
        ],
        ascending=[False, True, False],
    ).iloc[0]

    pareto = find_pareto_front(pooled)

    pareto.to_csv(
        OUTPUT_DIR / "pareto_front.csv",
        index=False,
    )

    pooled.to_csv(
        OUTPUT_DIR / "research_summary.csv",
        index=False,
    )

    repository_results = []

    for project, group in repositories.groupby(
        "project"
    ):
        best_recall = group["failure_recall"].max()

        best_rows = group[
            group["failure_recall"].eq(best_recall)
        ]

        repository_results.append({
            "project": project,
            "candidate_recall": float(
                group["candidate_recall"].iloc[0]
            ),
            "highest_observed_failure_recall": float(
                best_recall
            ),
            "best_observed_configurations": json.loads(
                best_rows.to_json(
                    orient="records"
                )
            ),
        })

    report = {
        "evaluation_type": "retrospective",
        "repositories": sorted(
            repositories["project"].unique().tolist()
        ),
        "algorithms": list(ALGORITHM_NAMES),
        "budgets_seconds": sorted(
            pooled["budget_seconds"].unique().tolist()
        ),
        "pooled_configurations": len(pooled),
        "repository_configurations": len(repositories),
        "best_observed_configuration": json.loads(
            best.to_json()
        ),
        "pareto_configurations": len(pareto),
        "repository_results": repository_results,
        "model_retrained": False,
        "optimization_rerun": False,
        "candidate_policy": "shared_ml_risk_shortlist",
        "runtime_measurement": "cumulative_serial_test_duration",
        "limitations": [
            "Retrospective candidate roster",
            "Uncalibrated model scores",
            "Estimated runtime does not guarantee actual feasibility",
            "Shared shortlist restricts all compared algorithms",
            "Observed best configurations are not independently validated",
            "Runtime reduction is not measured CI wall-clock speedup",
        ],
    }

    (
        OUTPUT_DIR / "research_report.json"
    ).write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    return report


def main():
    PLOT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    pooled, repositories = load_results()

    metrics = [
        (
            "failure_recall",
            "Failure Recall by Time Budget",
            "Failure recall (%)",
            "failure_recall.png",
        ),
        (
            "failure_run_detection_rate",
            "Failure Run Detection",
            "Detected failure runs (%)",
            "failure_run_detection.png",
        ),
        (
            "actual_runtime_reduction",
            "Cumulative Runtime Reduction",
            "Runtime reduction (%)",
            "runtime_reduction.png",
        ),
        (
            "test_reduction",
            "Test Execution Reduction",
            "Test reduction (%)",
            "test_reduction.png",
        ),
        (
            "actual_overrun_rate",
            "Actual Budget Overrun",
            "Budget overrun rate (%)",
            "budget_overrun.png",
        ),
    ]

    for column, title, ylabel, filename in metrics:
        plot_budget_metric(
            pooled,
            column,
            title,
            ylabel,
            filename,
        )

    plot_budget_metric(
        pooled,
        "mean_solver_seconds",
        "Solver Execution Time",
        "Mean solver time (seconds)",
        "solver_runtime.png",
        percentage=False,
        logarithmic=True,
    )

    plot_tradeoff(pooled)

    plot_repository_comparison(
        repositories
    )

    plot_candidate_recall(
        repositories
    )

    report = create_report(
        pooled,
        repositories,
    )

    print("\nBest observed configuration:")

    print(
        json.dumps(
            report["best_observed_configuration"],
            indent=4,
        )
    )

    print(
        "\nPareto configurations:",
        report["pareto_configurations"],
    )

    print("\nCharts generated:", len(
        list(PLOT_DIR.glob("*.png"))
    ))

    print("\nRESEARCH VISUALIZATION COMPLETED")


if __name__ == "__main__":
    main()
