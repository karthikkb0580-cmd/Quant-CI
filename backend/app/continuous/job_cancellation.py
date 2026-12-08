from sqlalchemy import case, update

from backend.app.continuous.job_auth import validate_job_credential
from backend.app.continuous.job_queue import database_now
from backend.app.continuous.job_submission import get_source_job
from backend.app.continuous.job_tables import background_jobs


jobs = background_jobs


def cancel_source_job(connection, principal, repository_id, job_id):
    principal.require_owner()

    validate_job_credential(
        connection,
        principal.owner_id,
        principal.credential_id,
        repository_id,
    )

    now = database_now(connection)

    queued = jobs.c.status == "queued"

    statement = (
        update(jobs)
        .where(
            jobs.c.id == job_id,
            jobs.c.owner_id == principal.owner_id,
            jobs.c.repository_id == repository_id,
            jobs.c.job_type == "source_analysis",
            jobs.c.status.in_(["queued", "running"]),
        )
        .values(
            cancel_requested=True,
            status=case(
                (queued, "cancelled"),
                else_=jobs.c.status,
            ),
            completed_at=case(
                (queued, now),
                else_=jobs.c.completed_at,
            ),
            error_code=case(
                (queued, "cancelled"),
                else_=jobs.c.error_code,
            ),
            updated_at=now,
        )
        .returning(*jobs.c)
    )

    result = connection.execute(
        statement
    ).mappings().one_or_none()

    if result is not None:
        return dict(result)

    return get_source_job(
        connection,
        principal,
        repository_id,
        job_id,
    )
