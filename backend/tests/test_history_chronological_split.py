import sqlite3

import pytest

from backend.app.history.chronological_split import create_chronological_split


def create_database(path):
    with sqlite3.connect(path) as connection:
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

        for index in range(20):
            sha = f"{index + 1:040x}"
            timestamp = f"2023-01-{index + 1:02d}T10:00:00+00:00"

            rows.append(
                (
                    "example",
                    f"run-{index}-a",
                    sha,
                    timestamp,
                    index % 2,
                )
            )

            rows.append(
                (
                    "example",
                    f"run-{index}-b",
                    sha,
                    timestamp,
                    0,
                )
            )

        connection.executemany(
            "INSERT INTO ci_executions VALUES (?, ?, ?, ?, ?)",
            rows,
        )


def test_split_preserves_all_commits(tmp_path):
    database = tmp_path / "history.sqlite3"
    output = tmp_path / "split.json"

    create_database(database)

    result = create_chronological_split(database, output)

    partitions = result["repositories"]["example"]

    total = sum(
        partitions[name]["commit_count"] for name in ("train", "validation", "test")
    )

    assert total == 20


def test_split_has_no_commit_overlap(tmp_path):
    database = tmp_path / "history.sqlite3"
    output = tmp_path / "split.json"

    create_database(database)

    result = create_chronological_split(database, output)

    partitions = result["repositories"]["example"]

    train = set(partitions["train"]["commit_shas"])
    validation = set(partitions["validation"]["commit_shas"])
    test = set(partitions["test"]["commit_shas"])

    assert not train & validation
    assert not train & test
    assert not validation & test


def test_split_is_chronological(tmp_path):
    database = tmp_path / "history.sqlite3"
    output = tmp_path / "split.json"

    create_database(database)

    result = create_chronological_split(database, output)

    partitions = result["repositories"]["example"]

    assert (
        partitions["train"]["latest_observed_at"]
        <= partitions["validation"]["earliest_observed_at"]
    )

    assert (
        partitions["validation"]["latest_observed_at"]
        <= partitions["test"]["earliest_observed_at"]
    )


def test_invalid_ratios_rejected(tmp_path):
    database = tmp_path / "history.sqlite3"
    output = tmp_path / "split.json"

    create_database(database)

    with pytest.raises(ValueError):
        create_chronological_split(
            database,
            output,
            train_ratio=0.90,
            validation_ratio=0.20,
        )


def test_split_manifest_created(tmp_path):
    database = tmp_path / "history.sqlite3"
    output = tmp_path / "split.json"

    create_database(database)

    create_chronological_split(database, output)

    assert output.is_file()
