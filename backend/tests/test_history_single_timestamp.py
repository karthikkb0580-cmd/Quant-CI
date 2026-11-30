import sqlite3

from backend.app.history.chronological_split import create_chronological_split


def test_single_timestamp_validation_partition(tmp_path):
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

        connection.executemany(
            "INSERT INTO ci_executions VALUES (?, ?, ?, ?, ?)",
            [
                ("example", "run-1", "a" * 40, "2023-01-01T10:00:00+00:00", 0),
                ("example", "run-2", "b" * 40, "2023-01-02T10:00:00+00:00", 0),
                ("example", "run-3", "c" * 40, "2023-01-03T10:00:00+00:00", 1),
            ],
        )

    result = create_chronological_split(
        database,
        output,
        train_ratio=0.34,
        validation_ratio=0.33,
    )

    partitions = result["repositories"]["example"]

    assert partitions["validation"]["commit_count"] == 1
    assert (
        partitions["train"]["latest_observed_at"]
        < partitions["validation"]["earliest_observed_at"]
    )
    assert (
        partitions["validation"]["latest_observed_at"]
        < partitions["test"]["earliest_observed_at"]
    )
