from fastapi import HTTPException
from sqlalchemy import func, select, update

from backend.app.continuous.job_auth import validate_job_credential
from backend.app.continuous.job_queue import database_now
from backend.app.continuous.job_tables import background_jobs
from backend.app.continuous.tables import repositories


jobs = background_jobs


def validate_source_repository(repository):
    if (repository.get("github_metadata") or {}).get("visibility") != "public":
        raise HTTPException(
            403,
            "Source analysis requires a verified public repository",
        )

    return repository


def prepare_source_job(connection, job):
    repository = validate_job_credential(
        connection,
        job["owner_id"],
        job["credential_id"],
        job["repository_id"],
    )

    return validate_source_repository(repository)["url"]


def publish_source_result(connection, job, source_url, report):
    if not isinstance(report, dict) or not report.get("commit_sha"):
        raise ValueError("Invalid source analysis report")

    repository = validate_job_credential(
        connection,
        job["owner_id"],
        job["credential_id"],
        job["repository_id"],
    )

    validate_source_repository(repository)

    if repository["url"] != source_url:
        raise HTTPException(
            409,
            "Repository configuration changed during analysis",
        )

    now = database_now(connection)

    result = connection.execute(
        update(jobs)
        .where(
            jobs.c.id == job["id"],
            jobs.c.owner_id == job["owner_id"],
            jobs.c.repository_id == job["repository_id"],
            jobs.c.credential_id == job["credential_id"],
            jobs.c.status == "running",
            jobs.c.lease_token == job["lease_token"],
            jobs.c.lease_expires_at > func.clock_timestamp(),
            jobs.c.cancel_requested.is_(False),
        )
        .values(
            status="completed",
            lease_token=None,
            lease_expires_at=None,
            completed_at=now,
            updated_at=now,
            error_code=None,
            result={
                "commit_sha": report["commit_sha"],
                "candidate_count": report.get("candidate_count", 0),
            },
        )
    )

    if result.rowcount != 1:
        return False

    connection.execute(
        update(repositories)
        .where(
            repositories.c.id == job["repository_id"],
            repositories.c.owner_id == job["owner_id"],
        )
        .values(source_analysis=report)
    )

    return True
