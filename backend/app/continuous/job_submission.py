from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.app.continuous.job_auth import validate_job_credential
from backend.app.continuous.job_queue import database_now
from backend.app.continuous.job_results import validate_source_repository
from backend.app.continuous.job_tables import background_jobs

jobs = background_jobs


def submit_source_job(connection, principal, repository_id):
    principal.require_owner()

    repository = validate_job_credential(
        connection,
        principal.owner_id,
        principal.credential_id,
        repository_id,
    )

    validate_source_repository(repository)

    now = database_now(connection)

    statement = (
        insert(jobs)
        .values(
            id=uuid4(),
            owner_id=principal.owner_id,
            repository_id=repository_id,
            credential_id=principal.credential_id,
            job_type="source_analysis",
            status="queued",
            attempts=0,
            max_attempts=3,
            available_at=now,
            created_at=now,
            updated_at=now,
            cancel_requested=False,
        )
        .on_conflict_do_nothing()
        .returning(*jobs.c)
    )

    created = connection.execute(statement).mappings().one_or_none()

    if created is not None:
        return dict(created), True

    existing = (
        connection.execute(
            select(jobs).where(
                jobs.c.owner_id == principal.owner_id,
                jobs.c.repository_id == repository_id,
                jobs.c.job_type == "source_analysis",
                jobs.c.status.in_(["queued", "running"]),
            )
        )
        .mappings()
        .one_or_none()
    )

    if existing is None:
        raise RuntimeError("Concurrent job state changed; retry submission")

    return dict(existing), False


def get_source_job(connection, principal, repository_id, job_id):
    principal.require_owner()

    validate_job_credential(
        connection,
        principal.owner_id,
        principal.credential_id,
        repository_id,
    )

    record = (
        connection.execute(
            select(jobs).where(
                jobs.c.id == job_id,
                jobs.c.owner_id == principal.owner_id,
                jobs.c.repository_id == repository_id,
                jobs.c.job_type == "source_analysis",
            )
        )
        .mappings()
        .one_or_none()
    )

    return dict(record) if record is not None else None


def public_job_view(job):
    return {
        "id": str(job["id"]),
        "repository_id": str(job["repository_id"]),
        "job_type": job["job_type"],
        "status": job["status"],
        "attempts": job["attempts"],
        "max_attempts": job["max_attempts"],
        "created_at": job["created_at"],
        "updated_at": job["updated_at"],
        "completed_at": job["completed_at"],
        "cancel_requested": job["cancel_requested"],
        "error_code": job["error_code"],
    }
