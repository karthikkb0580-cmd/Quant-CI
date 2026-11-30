import csv
import sqlite3

import pytest

from backend.app.history.import_csv import import_csv


FIELDS = [
    "project",
    "run_id",
    "timestamp",
    "commit_sha",
    "changed_files_text",
    "test_id",
    "failed",
    "duration_seconds",
]


def make_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def sample_row():
    return {
        "project": "activemq",
        "run_id": "activemq:PR-644:1:single",
        "timestamp": "2021-04-01 15:49:40+00:00",
        "commit_sha": "a0d740aac10dd06153ece5e97f3e750dc3dd6df8",
        "changed_files_text": "src/main/java/Test.java",
        "test_id": "org.example.TestExample",
        "failed": "0",
        "duration_seconds": "0.238",
    }


def test_import_valid_csv(tmp_path):
    source = tmp_path / "input.csv"
    database = tmp_path / "history.sqlite3"

    make_csv(source, [sample_row()])

    result = import_csv(source, database)

    assert result["status"] == "imported"
    assert result["imported_rows"] == 1

    with sqlite3.connect(database) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM ci_executions"
        ).fetchone()[0]

    assert count == 1


def test_import_is_idempotent(tmp_path):
    source = tmp_path / "input.csv"
    database = tmp_path / "history.sqlite3"

    make_csv(source, [sample_row()])

    import_csv(source, database)

    result = import_csv(source, database)

    assert result["status"] == "already_imported"


def test_invalid_label_rolls_back(tmp_path):
    source = tmp_path / "input.csv"
    database = tmp_path / "history.sqlite3"

    first = sample_row()
    second = sample_row().copy()

    second["test_id"] = "org.example.TestOther"
    second["failed"] = "unknown"

    make_csv(source, [first, second])

    with pytest.raises(ValueError):
        import_csv(source, database)

    with sqlite3.connect(database) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM ci_executions"
        ).fetchone()[0]

    assert count == 0


def test_duplicate_execution_rolls_back(tmp_path):
    source = tmp_path / "input.csv"
    database = tmp_path / "history.sqlite3"

    row = sample_row()

    make_csv(source, [row, row])

    with pytest.raises(sqlite3.IntegrityError):
        import_csv(source, database)

    with sqlite3.connect(database) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM ci_executions"
        ).fetchone()[0]

    assert count == 0


def test_negative_duration_rejected(tmp_path):
    source = tmp_path / "input.csv"
    database = tmp_path / "history.sqlite3"

    row = sample_row()
    row["duration_seconds"] = "-1"

    make_csv(source, [row])

    with pytest.raises(ValueError):
        import_csv(source, database)


def test_multiple_tests_same_run(tmp_path):
    source = tmp_path / "input.csv"
    database = tmp_path / "history.sqlite3"

    first = sample_row()
    second = sample_row().copy()

    second["test_id"] = "org.example.TestSecond"
    second["failed"] = "1"

    make_csv(source, [first, second])

    result = import_csv(source, database)

    assert result["imported_rows"] == 2

    with sqlite3.connect(database) as connection:
        failures = connection.execute(
            "SELECT SUM(failed) FROM ci_executions"
        ).fetchone()[0]

    assert failures == 1
