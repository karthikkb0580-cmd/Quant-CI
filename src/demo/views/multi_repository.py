import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parents[3]

RESULTS_DIR = (
    BASE_DIR
    / "results"
    / "multi_repository"
)

TRAINING_DIR = (
    RESULTS_DIR
    / "combined"
    / "training"
)

OPTIMIZATION_DIR = RESULTS_DIR / "optimization"

RESEARCH_DIR = RESULTS_DIR / "research"

ALGORITHM_NAMES = {
    "random": "Random",
    "shortest_first": "Shortest First",
    "historical_risk": "Historical Risk",
    "ml_risk": "ML Risk",
    "greedy": "Greedy",
    "ortools_cp_sat": "CP-SAT",
}

COLORS = [
    "#F5AD66",
    "#C87842",
    "#FFD4A3",
    "#A0A0A0",
    "#E8E8E8",
    "#8B684D",
]


@st.cache_data
def read_csv(path):
    path = Path(path)

    if not path.exists():
        return pd.DataFrame()

    return pd.read_csv(path)


@st.cache_data
def read_json(path):
    path = Path(path)

    if not path.exists():
        return {}

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def format_percent(value):
    return f"{float(value) * 100:.2f}%"


def format_number(value):
    return f"{int(value):,}"


def filter_results(
    dataframe,
    repository,
    budget,
):
    result = dataframe.copy()

    if repository != "All Repositories":
        result = result[
            result["project"].eq(
                repository.lower()
            )
        ]

    if budget is not None:
        result = result[
            result["budget_seconds"].eq(
                budget
            )
        ]

    return result.reset_index(drop=True)


def style_chart(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "color": "#F5F5F5",
            "family": "Arial",
        },
        margin={
            "l": 30,
            "r": 30,
            "t": 60,
            "b": 30,
        },
        legend_title_text="Algorithm",
    )

    fig.update_xaxes(
        gridcolor="rgba(255,255,255,0.06)"
    )

    fig.update_yaxes(
        gridcolor="rgba(255,255,255,0.06)"
    )

    return fig


def metric_chart(
    dataframe,
    column,
    title,
    percentage=True,
):
    data = dataframe.copy()

    data["Algorithm"] = data[
        "algorithm"
    ].map(ALGORITHM_NAMES).fillna(
        data["algorithm"]
    )

    if percentage:
        data[column] = data[column] * 100

    fig = px.bar(
        data,
        x="Algorithm",
        y=column,
        color="Algorithm",
        title=title,
        color_discrete_sequence=COLORS,
        text_auto=".2f",
    )

    fig.update_layout(
        showlegend=False
    )

    if percentage:
        fig.update_yaxes(
            ticksuffix="%"
        )

    return style_chart(fig)


def render_overview(report):
    st.subheader("Research Overview")

    best = report.get(
        "best_observed_configuration",
        {},
    )

    if not best:
        st.warning(
            "Research summary is unavailable."
        )

        return

    columns = st.columns(4)

    columns[0].metric(
        "Test Executions",
        format_number(best["total_tests"]),
    )

    columns[1].metric(
        "Recorded Failures",
        format_number(best["total_failures"]),
    )

    columns[2].metric(
        "Suite Runs",
        format_number(best["runs"]),
    )

    columns[3].metric(
        "Pareto Configurations",
        report.get(
            "pareto_configurations",
            0,
        ),
    )

    st.divider()

    st.subheader(
        "Best Observed Configuration"
    )

    algorithm = ALGORITHM_NAMES.get(
        best["algorithm"],
        best["algorithm"],
    )

    st.markdown(
        f"### {algorithm} · "
        f"{int(best['budget_seconds'])}s Budget"
    )

    columns = st.columns(4)

    columns[0].metric(
        "Failure Recall",
        format_percent(
            best["failure_recall"]
        ),
    )

    columns[1].metric(
        "Runtime Reduction",
        format_percent(
            best["actual_runtime_reduction"]
        ),
    )

    columns[2].metric(
        "Actual Budget Overrun",
        format_percent(
            best["actual_overrun_rate"]
        ),
    )

    columns[3].metric(
        "Missed Failure Runs",
        format_percent(
            1 - best["failure_run_detection_rate"]
        ),
    )

    st.info(
        "This configuration achieved the highest "
        "observed pooled failure recall. "
        "It is not an independently validated "
        "deployment recommendation."
    )


def render_model_comparison():
    report = read_json(
        TRAINING_DIR
        / "combined_training_report.json"
    )

    summary = read_csv(
        TRAINING_DIR
        / "test_summary.csv"
    )

    if not report or summary.empty:
        st.warning(
            "Combined model results are unavailable."
        )

        return

    st.subheader(
        "Combined Model Intelligence"
    )

    columns = st.columns(4)

    columns[0].metric(
        "Selected Model",
        report.get(
            "selected_model",
            "Unavailable",
        ),
    )

    columns[1].metric(
        "Training Executions",
        format_number(
            report.get("training_rows", 0)
        ),
    )

    columns[2].metric(
        "Predictive Features",
        report.get(
            "feature_count",
            0,
        ),
    )

    columns[3].metric(
        "Validation Macro AP",
        f"{report.get('selected_validation_macro_ap', 0):.4f}",
    )

    fig = px.bar(
        summary,
        x="repository",
        y="average_precision",
        color="method",
        barmode="group",
        title="Repository Average Precision",
        color_discrete_sequence=COLORS,
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch",
    )

    data = summary.copy()

    data["recall_at_10"] *= 100

    fig = px.bar(
        data,
        x="repository",
        y="recall_at_10",
        color="method",
        barmode="group",
        title="Failure Recall Within Top 10% of Tests",
        color_discrete_sequence=COLORS,
    )

    fig.update_yaxes(
        ticksuffix="%"
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch",
    )

    st.dataframe(
        summary,
        width="stretch",
        hide_index=True,
    )

    st.caption(
        "Model selection uses validation macro "
        "Average Precision. Model scores are "
        "not calibrated probabilities."
    )


def render_optimization():
    pooled = read_csv(
        OPTIMIZATION_DIR
        / "pooled_summary.csv"
    )

    repositories = read_csv(
        OPTIMIZATION_DIR
        / "optimization_summary.csv"
    )

    if pooled.empty or repositories.empty:
        st.warning(
            "Optimization results are unavailable."
        )

        return

    st.subheader(
        "Interactive Optimization Benchmark"
    )

    left, right = st.columns(2)

    with left:
        repository = st.selectbox(
            "Repository",
            [
                "All Repositories",
                "Karaf",
                "HBase",
            ],
            key="multi_repo_repository",
        )

    with right:
        budget = st.select_slider(
            "Estimated Budget",
            options=[60, 120, 300, 600],
            value=600,
            format_func=lambda value: (
                f"{value} seconds"
            ),
            key="multi_repo_budget",
        )

    source = (
        pooled
        if repository == "All Repositories"
        else repositories
    )

    filtered = filter_results(
        source,
        repository,
        budget,
    )

    if filtered.empty:
        st.warning(
            "No matching benchmark results."
        )

        return

    left, right = st.columns(2)

    with left:
        st.plotly_chart(
            metric_chart(
                filtered,
                "failure_recall",
                "Failure Recall",
            ),
            width="stretch",
        )

        st.plotly_chart(
            metric_chart(
                filtered,
                "actual_runtime_reduction",
                "Cumulative Runtime Reduction",
            ),
            width="stretch",
        )

    with right:
        st.plotly_chart(
            metric_chart(
                filtered,
                "actual_overrun_rate",
                "Actual Budget Overrun",
            ),
            width="stretch",
        )

        st.plotly_chart(
            metric_chart(
                filtered,
                "failure_run_detection_rate",
                "Failure Run Detection",
            ),
            width="stretch",
        )

    timing = filtered.copy()

    timing["solver_milliseconds"] = (
        timing["mean_solver_seconds"] * 1000
    )

    fig = metric_chart(
        timing,
        "solver_milliseconds",
        "Mean Selection Time (ms)",
        percentage=False,
    )

    fig.update_yaxes(
        type="log"
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )

    table = filtered[
        [
            "algorithm",
            "detected_failures",
            "total_failures",
            "failure_recall",
            "actual_runtime_reduction",
            "actual_overrun_rate",
            "failure_run_detection_rate",
        ]
    ].copy()

    table["algorithm"] = table[
        "algorithm"
    ].map(ALGORITHM_NAMES)

    for column in [
        "failure_recall",
        "actual_runtime_reduction",
        "actual_overrun_rate",
        "failure_run_detection_rate",
    ]:
        table[column] = table[
            column
        ].map(format_percent)

    st.dataframe(
        table,
        width="stretch",
        hide_index=True,
    )

    st.download_button(
        "Download Benchmark Results",
        data=filtered.to_csv(index=False),
        file_name="quantci_benchmark.csv",
        mime="text/csv",
        key="multi_repo_benchmark_download",
    )


def render_pareto():
    dataframe = read_csv(
        RESEARCH_DIR
        / "pareto_front.csv"
    )

    if dataframe.empty:
        st.warning(
            "Pareto analysis is unavailable."
        )

        return

    st.subheader(
        "Pareto-Optimal Configurations"
    )

    data = dataframe.copy()

    data["Algorithm"] = data[
        "algorithm"
    ].map(ALGORITHM_NAMES)

    data["Failure Recall"] = (
        data["failure_recall"] * 100
    )

    data["Runtime Reduction"] = (
        data["actual_runtime_reduction"] * 100
    )

    data["Budget Overrun"] = (
        data["actual_overrun_rate"] * 100
    )

    fig = px.scatter(
        data,
        x="Runtime Reduction",
        y="Failure Recall",
        color="Algorithm",
        size="Budget Overrun",
        hover_data=[
            "budget_seconds",
            "Budget Overrun",
        ],
        title="Failure Recall and Runtime Trade-off",
        color_discrete_sequence=COLORS,
    )

    fig.update_xaxes(
        ticksuffix="%"
    )

    fig.update_yaxes(
        ticksuffix="%"
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch",
    )

    st.caption(
        "Larger markers indicate higher "
        "actual budget overrun rates."
    )

    st.dataframe(
        dataframe,
        width="stretch",
        hide_index=True,
    )


def render_research_charts():
    plot_dir = RESEARCH_DIR / "plots"

    plots = sorted(
        plot_dir.glob("*.png")
    )

    if not plots:
        st.warning(
            "Research charts are unavailable."
        )

        return

    st.subheader(
        "Research Chart Gallery"
    )

    columns = st.columns(2)

    for index, path in enumerate(plots):
        with columns[index % 2]:
            st.image(
                str(path),
                caption=path.stem.replace(
                    "_",
                    " ",
                ).title(),
                width="stretch",
            )

    report_path = (
        RESEARCH_DIR
        / "research_report.json"
    )

    if report_path.exists():
        st.download_button(
            "Download Research Report",
            data=report_path.read_bytes(),
            file_name="quantci_research_report.json",
            mime="application/json",
            key="multi_repo_report_download",
        )


def render():
    st.markdown(
        "# Multi-Repository Intelligence"
    )

    st.caption(
        "Cross-project failure prediction, "
        "constrained optimization and research analytics."
    )

    report = read_json(
        RESEARCH_DIR
        / "research_report.json"
    )

    tabs = st.tabs([
        "Overview",
        "Combined Model",
        "Optimization",
        "Pareto Analysis",
        "Research Charts",
    ])

    with tabs[0]:
        render_overview(report)

    with tabs[1]:
        render_model_comparison()

    with tabs[2]:
        render_optimization()

    with tabs[3]:
        render_pareto()

    with tabs[4]:
        render_research_charts()

    st.divider()

    st.warning(
        "Research limitations: retrospective test "
        "rosters, shared ML candidate shortlists, "
        "uncalibrated risk scores and uncertain "
        "execution durations. Runtime reduction "
        "represents cumulative serial test duration, "
        "not measured CI wall-clock speedup."
    )