import csv
import json
import sqlite3

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

from backend.app.api import optimization
from backend.app.database import ROOT
from backend.app.history import migrate_sqlite as migration
from backend.app.history.import_csv import REQUIRED_COLUMNS, import_csv
from backend.app.main import app


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "history.csv"
    rows = [
        ("repo", "1", "shared", "train", "1", "0.1"),
        ("repo", "2", "shared", "train", "1", "0.3"),
        ("repo", "3", "slow", "train", "0", "10"),
        ("repo", "4", "heldout", "heldout", "1", "100"),
        ("other", "1", "shared", "train", "0", "500"),
        ("other", "2", "foreign", "train", "1", "1"),
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=sorted(REQUIRED_COLUMNS))
        writer.writeheader()
        for project, run_id, test_id, commit, failed, duration in rows:
            writer.writerow(
                {
                    "project": project,
                    "run_id": run_id,
                    "test_id": test_id,
                    "commit_sha": commit,
                    "failed": failed,
                    "duration_seconds": duration,
                    "timestamp": "2024-01-01T00:00:00Z",
                    "changed_files_text": "src/a.py\n雪.py",
                }
            )
    database = tmp_path / "history.sqlite3"
    import_csv(path, database)
    return database


def test_migration_preserves_rows_and_sequences(source, postgres):
    original = source.read_bytes()
    report = migration.migrate_sqlite(source, postgres, batch_size=2, expected_rows=6)
    assert report == {
        "status": "migrated",
        "tables": {"ci_executions": 6, "import_sources": 1},
        "projects": {"other": 2, "repo": 4},
    }
    assert (
        migration.migrate_sqlite(source, postgres, verify_only=True)["status"]
        == "verified"
    )
    assert source.read_bytes() == original
    with postgres.begin() as connection:
        next_id = connection.execute(
            text(
                "INSERT INTO ci_executions (project, run_id, test_id, commit_sha, observed_at, "
                "changed_files_text, failed, source_file, source_line) "
                "VALUES ('new', '1', 'test', 'sha', '2024-01-01', '', 0, 'new.csv', 2) RETURNING id"
            )
        ).scalar_one()
    assert next_id == 7


def test_wrong_source_count_leaves_destination_empty(source, postgres):
    with pytest.raises(ValueError, match="Expected 7 source rows"):
        migration.migrate_sqlite(source, postgres, expected_rows=7)
    with postgres.connect() as connection:
        assert (
            connection.execute(text("SELECT COUNT(*) FROM ci_executions")).scalar_one()
            == 0
        )


def test_existing_destination_is_not_overwritten(source, postgres):
    migration.migrate_sqlite(source, postgres)
    with pytest.raises(ValueError, match="Destination is not empty"):
        migration.migrate_sqlite(source, postgres)
    assert (
        migration.migrate_sqlite(source, postgres, verify_only=True)["tables"][
            "ci_executions"
        ]
        == 6
    )


def test_verification_detects_count_mismatch(source, postgres):
    migration.migrate_sqlite(source, postgres)
    with postgres.begin() as connection:
        connection.execute(text("DELETE FROM ci_executions WHERE id = 1"))
    with pytest.raises(ValueError, match="Verification failed"):
        migration.migrate_sqlite(source, postgres, verify_only=True)


def test_verification_detects_changed_data_with_same_count(source, postgres):
    migration.migrate_sqlite(source, postgres)
    with postgres.begin() as connection:
        connection.execute(text("UPDATE ci_executions SET failed = 0 WHERE id = 1"))
    with pytest.raises(ValueError, match="Verification failed"):
        migration.migrate_sqlite(source, postgres, verify_only=True)


def test_verification_failure_rolls_back_copy(source, postgres, monkeypatch):
    def fail_verification(source, destination):
        raise ValueError("Forced verification failure")

    monkeypatch.setattr(migration, "verify_copy", fail_verification)
    with pytest.raises(ValueError, match="Forced verification failure"):
        migration.migrate_sqlite(source, postgres)
    with postgres.connect() as connection:
        assert (
            connection.execute(text("SELECT COUNT(*) FROM ci_executions")).scalar_one()
            == 0
        )
        assert (
            connection.execute(text("SELECT COUNT(*) FROM import_sources")).scalar_one()
            == 0
        )


def test_null_duration_survives_copy(source, postgres):
    with sqlite3.connect(source) as connection:
        connection.execute(
            "UPDATE ci_executions SET duration_seconds = NULL WHERE id = 1"
        )
    migration.migrate_sqlite(source, postgres)
    with postgres.connect() as connection:
        assert (
            connection.execute(
                text("SELECT duration_seconds FROM ci_executions WHERE id = 1")
            ).scalar_one()
            is None
        )


def test_copy_constraint_failure_rolls_back_every_batch(source, postgres):
    with sqlite3.connect(source) as connection:
        connection.execute(
            "UPDATE ci_executions SET duration_seconds = -1 WHERE id = 6"
        )
    with pytest.raises(psycopg.errors.CheckViolation):
        migration.migrate_sqlite(source, postgres, batch_size=2)
    with postgres.connect() as connection:
        assert (
            connection.execute(text("SELECT COUNT(*) FROM ci_executions")).scalar_one()
            == 0
        )
        assert (
            connection.execute(text("SELECT COUNT(*) FROM import_sources")).scalar_one()
            == 0
        )


def test_verification_includes_import_provenance(source, postgres):
    migration.migrate_sqlite(source, postgres)
    with postgres.begin() as connection:
        connection.execute(text("UPDATE import_sources SET imported_rows = 5"))
    with pytest.raises(ValueError, match="Verification failed for import_sources"):
        migration.migrate_sqlite(source, postgres, verify_only=True)


def test_migration_schema_matches_metadata(postgres):
    with postgres.begin() as connection:
        config = Config(str(ROOT / "alembic.ini"))
        config.attributes["connection"] = connection
        command.check(config)
        indexes = {
            item["name"] for item in inspect(connection).get_indexes("ci_executions")
        }
    assert {
        "ix_ci_project_commit_test",
        "ix_ci_project_test",
        "ix_ci_observed_at",
    } <= indexes


def test_import_discover_optimize_uses_postgres_training_data(
    source, postgres, tmp_path, monkeypatch
):
    migration.migrate_sqlite(source, postgres)
    manifest_path = tmp_path / "results/history/chronological_split_v2.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(
        json.dumps({"repositories": {"repo": {"train": {"commit_shas": ["train"]}}}})
    )
    monkeypatch.setattr(
        optimization, "__file__", str(tmp_path / "backend/app/api/optimization.py")
    )
    monkeypatch.setattr("backend.app.database.postgres_engine", lambda url: postgres)
    with TestClient(app) as client:
        discovered = client.get(
            "/api/optimization/historical-tests", params={"repository": "repo"}
        )
        assert discovered.status_code == 200, discovered.text
        tests = discovered.json()["tests"]
        assert {item["test_id"] for item in tests} == {"shared", "slow"}
        shared = next(item for item in tests if item["test_id"] == "shared")
        assert shared["risk_score"] == 0.75
        assert shared["estimated_duration"] == pytest.approx(0.2)
        result = client.post(
            "/api/optimization/select-from-history",
            json={
                "repository": "repo",
                "budget_seconds": 0.2,
                "candidates": [
                    {
                        "test_id": item["test_id"],
                        "estimated_duration": item["estimated_duration"],
                    }
                    for item in tests
                ],
            },
        )
        assert result.status_code == 200, result.text
        assert result.json()["selected_tests"] == ["shared"]
        assert result.json()["estimated_duration_seconds"] <= 0.2
        assert result.json()["training_executions"] == 3
        assert (
            client.get(
                "/api/optimization/historical-tests",
                params={"repository": "repo' OR 1=1 --"},
            ).status_code
            == 422
        )
