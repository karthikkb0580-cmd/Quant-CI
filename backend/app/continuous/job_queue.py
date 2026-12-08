from datetime import timedelta
from uuid import uuid4

from sqlalchemy import case, func, select, update

from backend.app.continuous.job_tables import background_jobs

jobs = background_jobs


def database_now(connection):
    return connection.scalar(select(func.clock_timestamp()))


def recover_expired_jobs(connection):
    now = database_now(connection)

    cancelled = jobs.c.cancel_requested.is_(True)
    exhausted = jobs.c.attempts >= jobs.c.max_attempts
    terminal = cancelled | exhausted

    statement = (
        update(jobs)
        .where(
            jobs.c.status == "running",
            jobs.c.lease_expires_at <= now,
        )
        .values(
            status=case(
                (cancelled, "cancelled"),
                (exhausted, "failed"),
                else_="queued",
            ),
            lease_token=None,
            lease_expires_at=None,
            available_at=now,
            updated_at=now,
            completed_at=case(
                (terminal, now),
                else_=None,
            ),
            error_code=case(
                (cancelled, "cancelled"),
                (exhausted, "attempts_exhausted"),
                else_="lease_expired",
            ),
        )
    )

    return connection.execute(statement).rowcount


def claim_next_job(connection, lease_seconds=300):
    if not 30 <= lease_seconds <= 900:
        raise ValueError("Invalid lease duration")

    now = database_now(connection)

    candidate = connection.execute(
        select(jobs.c.id)
        .where(
            jobs.c.status == "queued",
            jobs.c.available_at <= now,
            jobs.c.cancel_requested.is_(False),
            jobs.c.attempts < jobs.c.max_attempts,
        )
        .order_by(
            jobs.c.available_at,
            jobs.c.created_at,
            jobs.c.id,
        )
        .limit(1)
        .with_for_update(skip_locked=True)
    ).scalar_one_or_none()

    if candidate is None:
        return None

    now = database_now(connection)

    result = (
        connection.execute(
            update(jobs)
            .where(
                jobs.c.id == candidate,
                jobs.c.status == "queued",
            )
            .values(
                status="running",
                attempts=jobs.c.attempts + 1,
                lease_token=uuid4(),
                lease_expires_at=now + timedelta(seconds=lease_seconds),
                updated_at=now,
                error_code=None,
            )
            .returning(*jobs.c)
        )
        .mappings()
        .one_or_none()
    )

    return dict(result) if result else None


def renew_lease(connection, job_id, lease_token, lease_seconds=300):
    if not 30 <= lease_seconds <= 900:
        raise ValueError("Invalid lease duration")

    now = database_now(connection)

    result = connection.execute(
        update(jobs)
        .where(
            jobs.c.id == job_id,
            jobs.c.status == "running",
            jobs.c.lease_token == lease_token,
            jobs.c.lease_expires_at > func.clock_timestamp(),
            jobs.c.cancel_requested.is_(False),
        )
        .values(
            lease_expires_at=now + timedelta(seconds=lease_seconds),
            updated_at=now,
        )
    )

    return result.rowcount == 1


def fail_job(
    connection,
    job_id,
    lease_token,
    error_code,
    retryable=False,
    retry_delay=30,
):
    if not 0 <= retry_delay <= 900:
        raise ValueError("Invalid retry delay")

    if error_code not in {
        "analysis_timeout",
        "analysis_failed",
        "authorization_failed",
        "repository_unavailable",
        "worker_interrupted",
    }:
        raise ValueError("Invalid error code")

    now = database_now(connection)

    cancelled = jobs.c.cancel_requested.is_(True)

    retry = jobs.c.attempts < jobs.c.max_attempts if retryable else False

    result = connection.execute(
        update(jobs)
        .where(
            jobs.c.id == job_id,
            jobs.c.status == "running",
            jobs.c.lease_token == lease_token,
            jobs.c.lease_expires_at > func.clock_timestamp(),
        )
        .values(
            status=case(
                (cancelled, "cancelled"),
                (retry, "queued"),
                else_="failed",
            ),
            lease_token=None,
            lease_expires_at=None,
            updated_at=now,
            available_at=now + timedelta(seconds=retry_delay),
            completed_at=case(
                (cancelled, now),
                (retry, None),
                else_=now,
            ),
            error_code=case(
                (cancelled, "cancelled"),
                else_=error_code,
            ),
        )
    )

    return result.rowcount == 1
