import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend.app.api import optimization
from backend.app.main import app


@pytest.fixture
def historical_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    root = tmp_path
    database = root / "data/processed/history/quantci_history.sqlite3"
    manifest = root / "results/history/chronological_split_v2.json"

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
                failed INTEGER
            )
            """
        )

        connection.executemany(
            """
            INSERT INTO ci_executions
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                ("repo", "1", "test_a", "train1", "2024-01-01", 1),
                ("repo", "2", "test_a", "train1", "2024-01-02", 1),
                ("repo", "3", "test_b", "train1", "2024-01-03", 0),
                ("repo", "4", "test_b", "train1", "2024-01-04", 0),
                ("repo", "5", "test_a", "valid1", "2024-02-01", 0),
                ("repo", "6", "test_a", "test1", "2024-03-01", 0),
                ("other", "7", "test_a", "train1", "2024-01-01", 0),
                ("other", "8", "foreign", "train1", "2024-01-01", 1),
                ("repo", "9", "heldout_only", "test1", "2024-03-01", 1),
            ],
        )

    manifest.write_text(
        json.dumps(
            {
                "schema_version": "1.1",
                "repositories": {
                    "repo": {
                        "train": {"commit_shas": ["train1"]},
                        "validation": {"commit_shas": ["valid1"]},
                        "test": {"commit_shas": ["test1"]},
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    original_path = optimization.Path

    class RootedPath(type(original_path())):
        pass

    def patched_path(value):
        if value == optimization.__file__:

            class FakeFile:
                def resolve(self):
                    class Resolved:
                        @property
                        def parents(self):
                            return [None, None, None, root]

                    return Resolved()

            return FakeFile()
        return original_path(value)

    monkeypatch.setattr(optimization, "Path", patched_path)

    return TestClient(app)


def test_training_only_scoring(historical_environment):
    response = historical_environment.post(
        "/api/optimization/select-from-history",
        json={
            "repository": "repo",
            "budget_seconds": 10,
            "candidates": [
                {"test_id": "test_a", "estimated_duration": 10},
                {"test_id": "test_b", "estimated_duration": 10},
            ],
        },
    )

    assert response.status_code == 200, response.text

    result = response.json()
    scores = {item["test_id"]: item["risk_score"] for item in result["predictions"]}

    assert scores["test_a"] == 0.75
    assert scores["test_b"] == 0.25
    assert result["training_executions"] == 4
    assert result["selected_tests"] == ["test_a"]
    assert result["risk_score_source"] == "historical_training_baseline"


@pytest.mark.parametrize("test_id", ["foreign", "unseen", "heldout_only"])
def test_candidates_outside_repository_training_history_rejected(
    historical_environment, test_id
):
    response = historical_environment.post(
        "/api/optimization/select-from-history",
        json={
            "repository": "repo",
            "budget_seconds": 10,
            "candidates": [
                {"test_id": "test_a", "estimated_duration": 1},
                {"test_id": test_id, "estimated_duration": 1},
            ],
        },
    )
    assert response.status_code == 422
    assert "selected repository's training history" in response.json()["detail"]


def test_duplicate_candidates_rejected(historical_environment):
    response = historical_environment.post(
        "/api/optimization/select-from-history",
        json={
            "repository": "repo",
            "budget_seconds": 10,
            "candidates": [
                {"test_id": "test_a", "estimated_duration": 5},
                {"test_id": "test_a", "estimated_duration": 5},
            ],
        },
    )

    assert response.status_code == 422


def test_unknown_repository_rejected(historical_environment):
    response = historical_environment.post(
        "/api/optimization/select-from-history",
        json={
            "repository": "missing",
            "budget_seconds": 10,
            "candidates": [{"test_id": "test_a", "estimated_duration": 5}],
        },
    )

    assert response.status_code == 422
