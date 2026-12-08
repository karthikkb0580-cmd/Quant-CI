from uuid import uuid4

from backend.app.continuous.job_cancellation import cancel_source_job
from backend.app.continuous.job_submission import submit_source_job
from backend.app.continuous.job_queue import claim_next_job
from backend.app.continuous.job_results import (
    prepare_source_job,
    publish_source_result,
)


def test_cancel_queued_job(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        job, _ = submit_source_job(
            connection, principal, repository_id
        )

        result = cancel_source_job(
            connection, principal, repository_id, job["id"]
        )

        assert result["status"] == "cancelled"
        assert result["cancel_requested"]
        assert result["completed_at"] is not None
        assert claim_next_job(connection) is None


def test_cancel_running_job(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        submit_source_job(
            connection, principal, repository_id
        )

        job = claim_next_job(connection)

        result = cancel_source_job(
            connection, principal, repository_id, job["id"]
        )

        assert result["status"] == "running"
        assert result["cancel_requested"]
        assert result["completed_at"] is None


def test_cancel_unknown_job(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        assert cancel_source_job(
            connection, principal, repository_id, uuid4()
        ) is None


def test_repeated_cancellation(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        job, _ = submit_source_job(
            connection, principal, repository_id
        )

        first = cancel_source_job(
            connection, principal, repository_id, job["id"]
        )

        second = cancel_source_job(
            connection, principal, repository_id, job["id"]
        )

        assert first["status"] == second["status"]
        assert first["completed_at"] == second["completed_at"]


def test_cancelled_job_releases_submission_slot(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        first, _ = submit_source_job(
            connection, principal, repository_id
        )

        cancel_source_job(
            connection, principal, repository_id, first["id"]
        )

        second, created = submit_source_job(
            connection, principal, repository_id
        )

        assert created
        assert first["id"] != second["id"]


def test_completed_job_remains_completed(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        submit_source_job(
            connection, principal, repository_id
        )

        job = claim_next_job(connection)
        url = prepare_source_job(connection, job)

        assert publish_source_result(
            connection,
            job,
            url,
            {
                "commit_sha": "c" * 40,
                "candidate_count": 0,
            },
        )

        result = cancel_source_job(
            connection, principal, repository_id, job["id"]
        )

        assert result["status"] == "completed"
        assert not result["cancel_requested"]
