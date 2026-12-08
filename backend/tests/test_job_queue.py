from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select, update

from backend.app.continuous.auth import issue_credential, utcnow
from backend.app.continuous.job_queue import (
    claim_next_job,
    fail_job,
    recover_expired_jobs,
    renew_lease,
)
from backend.app.continuous.job_tables import background_jobs
from backend.app.continuous.tables import (
    credentials,
    owners,
    repositories,
)


@pytest.fixture
def queued_job(postgres):
    now = utcnow()
    owner_id = uuid4()
    repository_id = uuid4()
    job_id = uuid4()

    with postgres.begin() as connection:
        connection.execute(
            owners.insert().values(
                id=owner_id,
                name="Queue Test Owner",
                created_at=now,
            )
        )

        issue_credential(
            connection,
            owner_id,
            "Queue Test Credential",
            ["owner"],
        )

        credential_id = connection.scalar(
            select(credentials.c.id).where(
                credentials.c.owner_id == owner_id
            )
        )

        connection.execute(
            repositories.insert().values(
                id=repository_id,
                owner_id=owner_id,
                provider="github",
                repository_owner="example",
                name="example",
                url="https://github.com/example/example",
                default_branch="main",
                status="active",
                mode="shadow",
                policy={},
                created_at=now,
                updated_at=now,
            )
        )

        connection.execute(
            background_jobs.insert().values(
                id=job_id,
                owner_id=owner_id,
                repository_id=repository_id,
                credential_id=credential_id,
                job_type="source_analysis",
                status="queued",
                attempts=0,
                max_attempts=3,
                available_at=now,
                created_at=now,
                updated_at=now,
            )
        )

    return job_id


def read_job(connection, job_id):
    return connection.execute(
        select(background_jobs).where(
            background_jobs.c.id == job_id
        )
    ).mappings().one()


def expire_job(connection, job_id):
    connection.execute(
        update(background_jobs)
        .where(background_jobs.c.id == job_id)
        .values(
            lease_expires_at=utcnow() - timedelta(seconds=10)
        )
    )


def test_empty_queue(postgres):
    with postgres.begin() as connection:
        assert claim_next_job(connection) is None


def test_claim_job(postgres, queued_job):
    with postgres.begin() as connection:
        job = claim_next_job(connection)

        assert job["id"] == queued_job
        assert job["status"] == "running"
        assert job["attempts"] == 1
        assert job["lease_token"] is not None
        assert job["lease_expires_at"] is not None


def test_prevent_duplicate_claim(postgres, queued_job):
    with postgres.begin() as connection:
        assert claim_next_job(connection) is not None
        assert claim_next_job(connection) is None


def test_concurrent_claim(postgres, queued_job):
    with postgres.begin() as first:
        job = claim_next_job(first)

        assert job["id"] == queued_job

        with postgres.begin() as second:
            assert claim_next_job(second) is None


def test_renew_lease(postgres, queued_job):
    with postgres.begin() as connection:
        job = claim_next_job(connection)

        assert renew_lease(
            connection,
            queued_job,
            job["lease_token"],
            lease_seconds=600,
        )

        current = read_job(connection, queued_job)

        assert current["lease_expires_at"] > job["lease_expires_at"]


def test_reject_wrong_lease(postgres, queued_job):
    with postgres.begin() as connection:
        claim_next_job(connection)

        assert not renew_lease(
            connection,
            queued_job,
            uuid4(),
        )


def test_recover_expired_job(postgres, queued_job):
    with postgres.begin() as connection:
        claim_next_job(connection)
        expire_job(connection, queued_job)

        assert recover_expired_jobs(connection) == 1

        job = read_job(connection, queued_job)

        assert job["status"] == "queued"
        assert job["lease_token"] is None
        assert job["attempts"] == 1


def test_recovery_exhausted_attempts(postgres, queued_job):
    with postgres.begin() as connection:
        for _ in range(3):
            claim_next_job(connection)
            expire_job(connection, queued_job)
            recover_expired_jobs(connection)

        job = read_job(connection, queued_job)

        assert job["status"] == "failed"
        assert job["attempts"] == 3
        assert job["completed_at"] is not None


def test_stale_worker_rejected(postgres, queued_job):
    with postgres.begin() as connection:
        original = claim_next_job(connection)

        expire_job(connection, queued_job)
        recover_expired_jobs(connection)

        replacement = claim_next_job(connection)

        assert replacement["lease_token"] != original["lease_token"]

        assert not renew_lease(
            connection,
            queued_job,
            original["lease_token"],
        )

        assert not fail_job(
            connection,
            queued_job,
            original["lease_token"],
            "analysis_failed",
        )


def test_retryable_failure(postgres, queued_job):
    with postgres.begin() as connection:
        job = claim_next_job(connection)

        assert fail_job(
            connection,
            queued_job,
            job["lease_token"],
            "analysis_timeout",
            retryable=True,
            retry_delay=60,
        )

        current = read_job(connection, queued_job)

        assert current["status"] == "queued"
        assert current["completed_at"] is None
        assert claim_next_job(connection) is None


def test_permanent_failure(postgres, queued_job):
    with postgres.begin() as connection:
        job = claim_next_job(connection)

        assert fail_job(
            connection,
            queued_job,
            job["lease_token"],
            "analysis_failed",
        )

        current = read_job(connection, queued_job)

        assert current["status"] == "failed"
        assert current["completed_at"] is not None


def test_cancelled_job_recovery(postgres, queued_job):
    with postgres.begin() as connection:
        claim_next_job(connection)

        connection.execute(
            update(background_jobs)
            .where(background_jobs.c.id == queued_job)
            .values(cancel_requested=True)
        )

        expire_job(connection, queued_job)
        recover_expired_jobs(connection)

        current = read_job(connection, queued_job)

        assert current["status"] == "cancelled"
        assert current["completed_at"] is not None


def test_expired_lease_cannot_renew(postgres, queued_job):
    with postgres.begin() as connection:
        job = claim_next_job(connection)

        expire_job(connection, queued_job)

        assert not renew_lease(
            connection,
            queued_job,
            job["lease_token"],
        )


def test_invalid_lease_duration(postgres):
    with postgres.begin() as connection:
        with pytest.raises(ValueError):
            claim_next_job(connection, lease_seconds=0)
