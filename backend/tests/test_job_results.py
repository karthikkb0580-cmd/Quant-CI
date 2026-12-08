from datetime import timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import select, update

from backend.app.continuous.auth import utcnow
from backend.app.continuous.job_queue import claim_next_job
from backend.app.continuous.job_results import (
    prepare_source_job,
    publish_source_result,
)
from backend.app.continuous.job_submission import submit_source_job
from backend.app.continuous.job_tables import background_jobs
from backend.app.continuous.tables import credentials, repositories



REPORT = {
    "commit_sha": "a" * 40,
    "candidate_count": 2,
    "candidates": ["test_login", "test_payment"],
    "execution_performed": False,
}


@pytest.fixture
def running_job(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        submit_source_job(
            connection,
            principal,
            repository_id,
        )

        job = claim_next_job(connection)
        url = prepare_source_job(connection, job)

    return job, url


def test_publish_result(postgres, running_job):
    job, url = running_job

    with postgres.begin() as connection:
        assert publish_source_result(
            connection, job, url, REPORT
        )

        status = connection.scalar(
            select(background_jobs.c.status).where(
                background_jobs.c.id == job["id"]
            )
        )

        report = connection.scalar(
            select(repositories.c.source_analysis).where(
                repositories.c.id == job["repository_id"]
            )
        )

        assert status == "completed"
        assert report == REPORT


def test_reject_duplicate_publication(postgres, running_job):
    job, url = running_job

    with postgres.begin() as connection:
        assert publish_source_result(
            connection, job, url, REPORT
        )

        assert not publish_source_result(
            connection, job, url, REPORT
        )


def test_expired_worker_cannot_publish(postgres, running_job):
    job, url = running_job

    with postgres.begin() as connection:
        connection.execute(
            update(background_jobs)
            .where(background_jobs.c.id == job["id"])
            .values(
                lease_expires_at=utcnow() - timedelta(seconds=1)
            )
        )

        assert not publish_source_result(
            connection, job, url, REPORT
        )


def test_cancelled_worker_cannot_publish(postgres, running_job):
    job, url = running_job

    with postgres.begin() as connection:
        connection.execute(
            update(background_jobs)
            .where(background_jobs.c.id == job["id"])
            .values(cancel_requested=True)
        )

        assert not publish_source_result(
            connection, job, url, REPORT
        )


def test_revoked_worker_cannot_publish(postgres, running_job):
    job, url = running_job

    with postgres.begin() as connection:
        connection.execute(
            update(credentials)
            .where(credentials.c.id == job["credential_id"])
            .values(revoked_at=utcnow())
        )

        with pytest.raises(HTTPException):
            publish_source_result(
                connection, job, url, REPORT
            )


def test_changed_repository_cannot_publish(postgres, running_job):
    job, url = running_job

    with postgres.begin() as connection:
        connection.execute(
            update(repositories)
            .where(repositories.c.id == job["repository_id"])
            .values(url="https://github.com/example/changed")
        )

        with pytest.raises(HTTPException):
            publish_source_result(
                connection, job, url, REPORT
            )


def test_private_repository_cannot_submit(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        connection.execute(
            update(repositories)
            .where(repositories.c.id == repository_id)
            .values(github_metadata={"visibility": "private"})
        )

        with pytest.raises(HTTPException) as error:
            submit_source_job(
                connection,
                principal,
                repository_id,
            )

        assert error.value.status_code == 403


def test_invalid_report(postgres, running_job):
    job, url = running_job

    with postgres.begin() as connection:
        with pytest.raises(ValueError):
            publish_source_result(
                connection, job, url, {}
            )


def test_visibility_change_blocks_publication(postgres, running_job):
    job, url = running_job

    with postgres.begin() as connection:
        connection.execute(
            update(repositories)
            .where(repositories.c.id == job["repository_id"])
            .values(github_metadata={"visibility": "private"})
        )

        with pytest.raises(HTTPException):
            publish_source_result(
                connection, job, url, REPORT
            )
