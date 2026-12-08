import asyncio
import time
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from backend.app.continuous import source_job_worker as worker
from backend.app.continuous.async_worker_guard import (
    async_source_worker_guard,
)
from backend.app.continuous.auth import issue_credential
from backend.app.continuous.worker_guard import source_worker_guard
from backend.app.core.config import Settings
from backend.app.main import create_app


def test_worker_disabled_by_default():
    assert not Settings().source_worker_enabled


def test_invalid_poll_interval():
    with pytest.raises(ValueError):
        Settings(source_worker_poll_seconds=0)


def test_async_guard_acquisition(postgres):
    async def execute():
        async with async_source_worker_guard(postgres) as acquired:
            assert acquired

    asyncio.run(execute())


def test_async_guard_exclusion(postgres):
    async def execute():
        async with async_source_worker_guard(postgres) as first:
            assert first

            async with async_source_worker_guard(postgres) as second:
                assert not second

    asyncio.run(execute())


def test_async_guard_release(postgres):
    async def execute():
        async with async_source_worker_guard(postgres) as acquired:
            assert acquired

    asyncio.run(execute())

    with source_worker_guard(postgres) as acquired:
        assert acquired


def test_worker_disabled_lifecycle():
    application = create_app(
        Settings(
            environment="test",
            source_worker_enabled=False,
        )
    )

    with TestClient(application):
        assert len(application.state.background_tasks) == 1

    assert all(
        task.done()
        for task in application.state.background_tasks
    )


def test_worker_enabled_lifecycle(postgres):
    application = create_app(
        Settings(
            environment="test",
            source_worker_enabled=True,
            source_worker_poll_seconds=1,
        )
    )

    application.state.live_engine = postgres

    with TestClient(application):
        assert len(application.state.background_tasks) == 2

    assert all(
        task.done()
        for task in application.state.background_tasks
    )


def test_worker_processes_submitted_job(
    postgres,
    identity,
    monkeypatch,
):
    principal, repository_id = identity

    report = {
        "commit_sha": "d" * 40,
        "candidate_count": 2,
        "candidates": ["test_a", "test_b"],
        "execution_performed": False,
    }

    monkeypatch.setattr(
        worker,
        "execute_source_analysis",
        AsyncMock(return_value=report),
    )

    with postgres.begin() as connection:
        _, token = issue_credential(
            connection,
            principal.owner_id,
            "Lifecycle Test",
            ["owner"],
        )

    application = create_app(
        Settings(
            environment="test",
            source_worker_enabled=True,
            source_worker_poll_seconds=1,
        )
    )

    application.state.live_engine = postgres

    headers = {
        "Authorization": f"Bearer {token}",
    }

    url = f"/api/v1/repositories/{repository_id}/source-jobs"

    with TestClient(application) as client:
        response = client.post(url, headers=headers)

        assert response.status_code == 202

        job_id = response.json()["id"]

        deadline = time.monotonic() + 15

        while time.monotonic() < deadline:
            response = client.get(
                f"{url}/{job_id}",
                headers=headers,
            )

            assert response.status_code == 200

            status = response.json()["status"]

            if status == "completed":
                break

            assert status not in {"failed", "cancelled"}

            time.sleep(0.25)

        else:
            pytest.fail("Worker did not complete the queued job")

        result = client.get(
            f"/api/v1/repositories/{repository_id}/source-analysis",
            headers=headers,
        )

        assert result.status_code == 200
        assert result.json()["commit_sha"] == report["commit_sha"]
