import asyncio
from unittest.mock import AsyncMock

from sqlalchemy import select, update

from backend.app.continuous import source_job_worker as worker
from backend.app.continuous.job_submission import submit_source_job
from backend.app.continuous.job_tables import background_jobs
from backend.app.continuous.tables import credentials, repositories
from backend.app.continuous.auth import utcnow


REPORT = {
    "commit_sha": "b" * 40,
    "candidate_count": 2,
    "candidates": ["test_one", "test_two"],
    "execution_performed": False,
}


def create_running_job(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        submit_source_job(
            connection,
            principal,
            repository_id,
        )

    job = worker.claim(postgres)

    assert job is not None

    return job


def read_job(postgres, job_id):
    with postgres.connect() as connection:
        return dict(
            connection.execute(
                select(background_jobs).where(
                    background_jobs.c.id == job_id
                )
            ).mappings().one()
        )


def test_worker_success(postgres, identity, monkeypatch):
    job = create_running_job(postgres, identity)

    executor = AsyncMock(return_value=REPORT)

    monkeypatch.setattr(
        worker,
        "execute_source_analysis",
        executor,
    )

    assert asyncio.run(
        worker.process_source_job(postgres, job)
    )

    current = read_job(postgres, job["id"])

    assert current["status"] == "completed"
    assert current["result"]["commit_sha"] == REPORT["commit_sha"]

    executor.assert_awaited_once()

    with postgres.connect() as connection:
        stored = connection.scalar(
            select(repositories.c.source_analysis).where(
                repositories.c.id == job["repository_id"]
            )
        )

    assert stored == REPORT


def test_worker_timeout(postgres, identity, monkeypatch):
    job = create_running_job(postgres, identity)

    monkeypatch.setattr(
        worker,
        "execute_source_analysis",
        AsyncMock(
            side_effect=worker.SourceAnalysisTimeout("Timeout")
        ),
    )

    assert not asyncio.run(
        worker.process_source_job(postgres, job)
    )

    current = read_job(postgres, job["id"])

    assert current["status"] == "queued"
    assert current["error_code"] == "analysis_timeout"
    assert current["attempts"] == 1


def test_worker_permanent_failure(postgres, identity, monkeypatch):
    job = create_running_job(postgres, identity)

    monkeypatch.setattr(
        worker,
        "execute_source_analysis",
        AsyncMock(
            side_effect=worker.SourceAnalysisFailure("Failed")
        ),
    )

    assert not asyncio.run(
        worker.process_source_job(postgres, job)
    )

    current = read_job(postgres, job["id"])

    assert current["status"] == "failed"
    assert current["error_code"] == "analysis_failed"


def test_worker_revoked_credential(postgres, identity, monkeypatch):
    job = create_running_job(postgres, identity)

    with postgres.begin() as connection:
        connection.execute(
            update(credentials)
            .where(credentials.c.id == job["credential_id"])
            .values(revoked_at=utcnow())
        )

    executor = AsyncMock(return_value=REPORT)

    monkeypatch.setattr(
        worker,
        "execute_source_analysis",
        executor,
    )

    assert not asyncio.run(
        worker.process_source_job(postgres, job)
    )

    executor.assert_not_awaited()

    current = read_job(postgres, job["id"])

    assert current["status"] == "failed"
    assert current["error_code"] == "authorization_failed"


def test_worker_unexpected_failure(postgres, identity, monkeypatch):
    job = create_running_job(postgres, identity)

    monkeypatch.setattr(
        worker,
        "execute_source_analysis",
        AsyncMock(side_effect=RuntimeError("Unexpected failure")),
    )

    assert not asyncio.run(
        worker.process_source_job(postgres, job)
    )

    current = read_job(postgres, job["id"])

    assert current["status"] == "queued"
    assert current["error_code"] == "worker_interrupted"


def test_worker_cancelled_publication(postgres, identity, monkeypatch):
    job = create_running_job(postgres, identity)

    async def execute(url, timeout):
        with postgres.begin() as connection:
            connection.execute(
                update(background_jobs)
                .where(background_jobs.c.id == job["id"])
                .values(cancel_requested=True)
            )

        return REPORT

    monkeypatch.setattr(
        worker,
        "execute_source_analysis",
        execute,
    )

    assert not asyncio.run(
        worker.process_source_job(postgres, job)
    )

    current = read_job(postgres, job["id"])

    assert current["status"] == "cancelled"
    assert current["result"] is None
