import sqlite3

import pytest

from backend.app.history.chronological_split import (
    create_chronological_split,
    find_valid_boundaries,
)


def test_overlapping_commit_intervals_are_not_split():
    commits = [
        {
            "earliest_observed_at": "2023-01-01",
            "latest_observed_at": "2023-01-01",
        },
        {
            "earliest_observed_at": "2023-01-02",
            "latest_observed_at": "2023-01-10",
        },
        {
            "earliest_observed_at": "2023-01-03",
            "latest_observed_at": "2023-01-03",
        },
        {
            "earliest_observed_at": "2023-01-11",
            "latest_observed_at": "2023-01-11",
        },
        {
            "earliest_observed_at": "2023-01-12",
            "latest_observed_at": "2023-01-12",
        },
    ]

    train_end, validation_end = find_valid_boundaries(
        commits,
        0.40,
        0.20,
    )

    assert train_end != 2
    assert train_end < validation_end


def test_rejects_impossible_three_way_split():
    commits = [
        {
            "earliest_observed_at": "2023-01-01",
            "latest_observed_at": "2023-01-10",
        },
        {
            "earliest_observed_at": "2023-01-02",
            "latest_observed_at": "2023-01-09",
        },
        {
            "earliest_observed_at": "2023-01-03",
            "latest_observed_at": "2023-01-08",
        },
    ]

    with pytest.raises(ValueError):
        find_valid_boundaries(commits, 0.70, 0.15)


def test_strict_split_preserves_all_records(tmp_path):
    database = tmp_path / "history.sqlite3"
    output = tmp_path / "split.json"

    with sqlite3.connect(database) as connection:
        connection.execute("""
            CREATE TABLE ci_executions (
                project TEXT,
                run_id TEXT,
                commit_sha TEXT,
                observed_at TEXT,
                failed INTEGER
            )
        """)

        rows = []

        for index in range(12):
            rows.append(
                (
                    "example",
                    f"run-{index}",
                    f"{index + 1:040x}",
                    f"2023-01-{index + 1:02d}T10:00:00+00:00",
                    index % 2,
                )
            )

        connection.executemany(
            "INSERT INTO ci_executions VALUES (?, ?, ?, ?, ?)",
            rows,
        )

    result = create_chronological_split(database, output)

    partitions = result["repositories"]["example"]

    assert (
        sum(
            partitions[name]["test_executions"]
            for name in ("train", "validation", "test")
        )
        == 12
    )

    assert (
        partitions["train"]["latest_observed_at"]
        < partitions["validation"]["earliest_observed_at"]
    )

    assert (
        partitions["validation"]["latest_observed_at"]
        < partitions["test"]["earliest_observed_at"]
    )
