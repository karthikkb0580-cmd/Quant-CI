from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, select, text, update

from backend.app.continuous.auth import utcnow
from backend.app.continuous.collection_tables import collections
from backend.app.continuous.tables import executions, runs
from backend.tests.test_python_collector import archive
from backend.tests.test_repository_ownership import headers, register
from integrations.python_collector.collector import COLLECTION_LOCK
from integrations.python_collector.github_client import CollectionError


class GitHubFixture:
    downloads = 0
    fail = False
    attempt = 1
    empty = False

    def __init__(self, token=None):
        self.token = token

    def get(self, path):
        return {
            "id": 42,
            "default_branch": "main",
            "private": False,
            "language": "Python",
        }

    def pages(self, path, key, limit=100, params=None):
        now = (utcnow() - timedelta(days=1)).isoformat()
        if key == "workflows":
            return iter([{"id": 1, "name": "Tests", "state": "active"}])
        if key == "workflow_runs":
            return iter(
                [
                    {
                        "id": 123,
                        "workflow_id": 1,
                        "run_attempt": self.attempt,
                        "head_sha": "abcdef12",
                        "head_branch": "main",
                        "created_at": now,
                        "run_started_at": now,
                        "updated_at": now,
                        "conclusion": "success",
                    }
                ]
            )
        return iter(
            []
            if self.empty
            else [{"id": 7, "name": "pytest-results", "expired": False}]
        )

    def artifact(self, slug, artifact_id):
        type(self).downloads += 1
        if self.fail:
            raise CollectionError("network_error", "unavailable")
        return archive(
            content=b'<testsuite><testcase name="a" time="0.2"><failure/></testcase><testcase name="b"><skipped/></testcase></testsuite>'
        )


def test_backfill_is_private_persistent_idempotent_and_not_readiness_evidence(
    live, monkeypatch
):
    client, engine, tokens = live
    monkeypatch.setattr(
        "integrations.python_collector.collector.GitHubClient", GitHubFixture
    )
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    empty = client.get(path + "/data-quality", headers=headers(tokens[0])).json()
    assert empty["historical_failure_rate"] is None
    assert empty["duration_coverage"] is None
    assert empty["daily_outcomes"] == []
    request = {"github_token": "not-a-real-secret"}
    first = client.post(path + "/collections", json=request, headers=headers(tokens[0]))
    assert first.status_code == 202, first.text
    assert "not-a-real-secret" not in first.text
    job_id = first.json()["id"]
    job = client.get(path + "/collections/" + job_id, headers=headers(tokens[0])).json()
    assert job["status"] == "completed", job
    assert job["summary"]["report_observations"] == 2
    assert (
        client.get(path + "/collections", headers=headers(tokens[1])).status_code == 404
    )
    assert (
        client.post(
            path + "/collections", json={}, headers=headers(tokens[1])
        ).status_code
        == 404
    )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(executions)) == 2
        row = connection.execute(select(runs)).mappings().one()
        assert row["source_type"] == "historical_github_artifact"
        assert row["complete"] is False
        assert row["mode"] == "unknown"
        assert row["exit_code"] is None
        assert row["source_metadata"]["job_identity"] is None
        assert "not-a-real-secret" not in str(
            connection.execute(select(collections)).mappings().all()
        )
    second = client.post(path + "/collections", json={}, headers=headers(tokens[0]))
    assert second.status_code == 202
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(executions)) == 2
    ready = client.get(path + "/readiness", headers=headers(tokens[0])).json()
    assert ready["history"]["full_runs"] == 0
    assert ready["selective_ready"] is False
    quality = client.get(path + "/data-quality", headers=headers(tokens[0])).json()
    assert quality["observations"] == 2
    assert quality["failed"] == 1
    assert quality["skipped"] == 1
    assert quality["historical_failure_rate"] == 1
    assert quality["duration_coverage"] == 0.5
    assert (
        client.get(path + "/data-quality", headers=headers(tokens[1])).status_code
        == 404
    )
    assert (
        client.post(
            path + f"/collections/{job_id}/resume", json={}, headers=headers(tokens[0])
        ).status_code
        == 202
    )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(executions)) == 2


def test_retry_checkpoint_cancel_and_global_concurrency(live, monkeypatch):
    client, engine, tokens = live
    monkeypatch.setattr(
        "integrations.python_collector.collector.GitHubClient", GitHubFixture
    )
    monkeypatch.setattr(GitHubFixture, "fail", True)
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    job = client.post(path + "/collections", json={}, headers=headers(tokens[0])).json()
    endpoint = path + "/collections/" + job["id"]
    assert (
        client.get(endpoint, headers=headers(tokens[0])).json()["status"]
        == "temporarily_unavailable"
    )
    monkeypatch.setattr(GitHubFixture, "fail", False)
    assert (
        client.post(
            endpoint + "/resume", json={}, headers=headers(tokens[0])
        ).status_code
        == 202
    )
    assert (
        client.get(endpoint, headers=headers(tokens[0])).json()["status"] == "completed"
    )
    with engine.connect() as connection:
        connection.execute(
            text("SELECT pg_advisory_lock(:key)"), {"key": COLLECTION_LOCK}
        )
        try:
            job = client.post(
                path + "/collections", json={}, headers=headers(tokens[0])
            ).json()
            current = client.get(
                path + "/collections/" + job["id"], headers=headers(tokens[0])
            ).json()
            assert current["error_code"] == "collector_busy"
        finally:
            connection.execute(
                text("SELECT pg_advisory_unlock(:key)"), {"key": COLLECTION_LOCK}
            )
    with engine.begin() as connection:
        connection.execute(
            update(collections)
            .where(collections.c.id == UUID(job["id"]))
            .values(status="queued", updated_at=utcnow())
        )
    assert (
        client.post(
            path + "/collections", json={}, headers=headers(tokens[0])
        ).status_code
        == 409
    )
    assert client.post(
        path + "/collections/" + job["id"] + "/cancel", headers=headers(tokens[0])
    ).json()["cancel_requested"]
    with engine.begin() as connection:
        connection.execute(
            update(collections)
            .where(collections.c.id == UUID(job["id"]))
            .values(updated_at=utcnow() - timedelta(minutes=16))
        )
    assert client.get(path + "/collection-status", headers=headers(tokens[0])).json()[
        "interrupted"
    ]


def test_dry_run_empty_and_ambiguous_retries_do_not_ingest(live, monkeypatch):
    client, engine, tokens = live
    monkeypatch.setattr(
        "integrations.python_collector.collector.GitHubClient", GitHubFixture
    )
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    for options, expected in (
        ({"dry_run": True}, "discovery_completed"),
        ({}, "partially_completed"),
    ):
        if not options:
            monkeypatch.setattr(GitHubFixture, "attempt", 2)
        job = client.post(
            path + "/collections", json=options, headers=headers(tokens[0])
        ).json()
        assert (
            client.get(
                path + "/collections/" + job["id"], headers=headers(tokens[0])
            ).json()["status"]
            == expected
        )
    monkeypatch.setattr(GitHubFixture, "empty", True)
    client.post(path + "/collections", json={}, headers=headers(tokens[0]))
    assert (
        client.get(path + "/collection-status", headers=headers(tokens[0])).json()[
            "status"
        ]
        == "no_downloadable_reports"
    )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(executions)) == 0


def test_connect_verifies_metadata_without_granting_github_ownership(live, monkeypatch):
    client, _, tokens = live
    monkeypatch.setattr(
        "integrations.python_collector.github_client.GitHubClient", GitHubFixture
    )
    result = client.post(
        "/api/v1/repositories/connect",
        json={
            "url": "https://github.com/org/repo.git",
            "external_id": "999",
            "default_branch": "wrong",
        },
        headers=headers(tokens[0]),
    )
    assert result.status_code == 201, result.text
    body = result.json()
    assert body["external_id"] == "42"
    assert body["default_branch"] == "main"
    assert body["github_metadata"]["integration_authority"] == "read_access_only"
