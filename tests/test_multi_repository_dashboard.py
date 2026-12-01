import pandas as pd
import pytest

from src.demo.views.multi_repository import (
    filter_results,
    format_number,
    format_percent,
    metric_chart,
    read_csv,
    read_json,
    style_chart,
)


@pytest.fixture
def sample():
    return pd.DataFrame(
        {
            "project": [
                "karaf",
                "karaf",
                "hbase",
                "hbase",
            ],
            "algorithm": [
                "greedy",
                "random",
                "greedy",
                "random",
            ],
            "budget_seconds": [
                120,
                600,
                120,
                600,
            ],
            "failure_recall": [
                0.5,
                0.6,
                0.4,
                0.3,
            ],
        }
    )


def test_percentage():
    assert format_percent(0.5) == "50.00%"


def test_zero_percentage():
    assert format_percent(0) == "0.00%"


def test_full_percentage():
    assert format_percent(1) == "100.00%"


def test_number():
    assert format_number(196729) == "196,729"


def test_zero_number():
    assert format_number(0) == "0"


def test_repository_filter(sample):
    result = filter_results(
        sample,
        "Karaf",
        None,
    )

    assert len(result) == 2

    assert result["project"].eq("karaf").all()


def test_budget_filter(sample):
    result = filter_results(
        sample,
        "All Repositories",
        120,
    )

    assert len(result) == 2


def test_combined_filter(sample):
    result = filter_results(
        sample,
        "HBase",
        600,
    )

    assert len(result) == 1

    assert result.iloc[0]["algorithm"] == "random"


def test_empty_filter(sample):
    result = filter_results(
        sample,
        "HBase",
        999,
    )

    assert result.empty


def test_original_dataframe_unchanged(sample):
    original = sample.copy()

    filter_results(
        sample,
        "Karaf",
        120,
    )

    pd.testing.assert_frame_equal(
        sample,
        original,
    )


def test_metric_chart(sample):
    figure = metric_chart(
        sample,
        "failure_recall",
        "Failure Recall",
    )

    assert len(figure.data) > 0


def test_chart_style(sample):
    figure = metric_chart(
        sample,
        "failure_recall",
        "Failure Recall",
    )

    figure = style_chart(figure)

    assert figure.layout.paper_bgcolor == ("rgba(0,0,0,0)")


def test_missing_csv(tmp_path):
    result = read_csv(tmp_path / "missing.csv")

    assert result.empty


def test_missing_json(tmp_path):
    result = read_json(tmp_path / "missing.json")

    assert result == {}


def test_existing_csv(tmp_path):
    path = tmp_path / "sample.csv"

    path.write_text(
        "value\n1\n2\n",
        encoding="utf-8",
    )

    result = read_csv(path)

    assert len(result) == 2


def test_existing_json(tmp_path):
    path = tmp_path / "sample.json"

    path.write_text(
        '{"value": 42}',
        encoding="utf-8",
    )

    assert read_json(path)["value"] == 42
