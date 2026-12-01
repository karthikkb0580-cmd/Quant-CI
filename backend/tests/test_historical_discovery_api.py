import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend.app.api import optimization
from backend.app.main import app


@pytest.fixture
def discovery_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    database = tmp_path / "data/processed/history/quantci_history.sqlite3"
    manifest = tmp_path / "results/history/chronological_split_v2.json"

    database.parent.mkdir(parents=True)
    manifest.parent.mkdir(parents=True)

    with sqlite3.connect(database) as connection:
        connection.execute(
            """
            CREATE TABLE ci_executions (
                project TEXT,
                run_id TEXT,
                test_id TEXT,
                commit_sha TEXT,
                observed_at TEXT,
                failed INTEGER,
                duration_seconds REAL
            )
            """
        )

        connection.executemany(
            """
            INSERT INTO ci_executions
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("repo", "1", "test_a", "train", "2024-01-01", 1, 4.0),
                ("repo", "2", "test_a", "train", "2024-01-02", 0, 6.0),
                ("repo", "3", "test_b", "train", "2024-01-03", 0, 10.0),
                ("repo", "4", "test_a", "validation", "2024-02-01", 1, 100.0),
                ("repo", "5", "test_c", "test", "2024-03-01", 1, 200.0),
                ("other", "6", "test_a", "train", "2024-01-01", 1, 500.0),
            ],
        )

    manifest.write_text(
        json.dumps(
            {
                "schema_version": "1.1",
                "repositories": {
                    "repo": {
                        "train": {"commit_shas": ["train"]},
                        "validation": {"commit_shas": ["validation"]},
                        "test": {"commit_shas": ["test"]},
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    original_path = optimization.Path

    def patched_path(value):
        if value == optimization.__file__:

            class FakeFile:
                def resolve(self):
                    class Resolved:
                        @property
                        def parents(self):
                            return [None, None, None, tmp_path]

                    return Resolved()

            return FakeFile()
        return original_path(value)

    monkeypatch.setattr(optimization, "Path", patched_path)

    return TestClient(app)


def test_discovery_uses_training_only(discovery_environment):
    response = discovery_environment.get(
        "/api/optimization/historical-tests",
        params={"repository": "repo", "limit": 10},
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["returned_count"] == 2

    tests = {item["test_id"]: item for item in data["tests"]}

    assert set(tests) == {"test_a", "test_b"}

    assert tests["test_a"]["historical_executions"] == 2
    assert tests["test_a"]["historical_failures"] == 1
    assert tests["test_a"]["risk_score"] == 0.5
    assert tests["test_a"]["estimated_duration"] == 5.0

    assert tests["test_b"]["historical_executions"] == 1
    assert tests["test_b"]["historical_failures"] == 0
    assert tests["test_b"]["risk_score"] == 1 / 3
    assert tests["test_b"]["estimated_duration"] == 10.0


def test_discovery_limit(discovery_environment):
    response = discovery_environment.get(
        "/api/optimization/historical-tests",
        params={"repository": "repo", "limit": 1},
    )

    assert response.status_code == 200
    assert response.json()["returned_count"] == 1


def test_discovery_rejects_unknown_repository(discovery_environment):
    response = discovery_environment.get(
        "/api/optimization/historical-tests",
        params={"repository": "missing", "limit": 10},
    )

    assert response.status_code == 422


def test_discovery_rejects_invalid_limit(discovery_environment):
    response = discovery_environment.get(
        "/api/optimization/historical-tests",
        params={"repository": "repo", "limit": 201},
    )

    assert response.status_code == 422


def test_discovery_to_optimization(discovery_environment):
    discovered = discovery_environment.get(
        "/api/optimization/historical-tests",
        params={"repository": "repo", "limit": 10},
    )

    assert discovered.status_code == 200

    candidates = [
        {
            "test_id": item["test_id"],
            "estimated_duration": item["estimated_duration"],
        }
        for item in discovered.json()["tests"]
    ]

    response = discovery_environment.post(
        "/api/optimization/select-from-history",
        json={
            "repository": "repo",
            "budget_seconds": 5,
            "candidates": candidates,
        },
    )

    assert response.status_code == 200, response.text

    result = response.json()

    assert result["selected_tests"] == ["test_a"]
    assert result["estimated_duration_seconds"] == 5
    assert result["training_executions"] == 3
