import asyncio
import logging

from fastapi import HTTPException

from backend.app.continuous.job_queue import (
    claim_next_job,
    fail_job,
    recover_expired_jobs,
)
from backend.app.continuous.job_results import (
    prepare_source_job,
    publish_source_result,
)
from backend.app.intelligence.source_executor import (
    SourceAnalysisFailure,
    SourceAnalysisTimeout,
    execute_source_analysis,
)


logger = logging.getLogger("quantci")


def claim(engine):
    with engine.begin() as connection:
        recover_expired_jobs(connection)
        return claim_next_job(connection, lease_seconds=300)


def prepare(engine, job):
    with engine.begin() as connection:
        return prepare_source_job(connection, job)


def publish(engine, job, url, report):
    with engine.begin() as connection:
        return publish_source_result(
            connection,
            job,
            url,
            report,
        )


def record_failure(engine, job, code, retryable=False):
    with engine.begin() as connection:
        return fail_job(
            connection,
            job["id"],
            job["lease_token"],
            code,
            retryable=retryable,
            retry_delay=30,
        )


async def process_source_job(engine, job):
    try:
        url = await asyncio.to_thread(
            prepare,
            engine,
            job,
        )

        report = await execute_source_analysis(
            url,
            timeout=210,
        )

        published = await asyncio.to_thread(
            publish,
            engine,
            job,
            url,
            report,
        )

        if not published:
            await asyncio.to_thread(
                record_failure,
                engine,
                job,
                "worker_interrupted",
            )

        return published

    except SourceAnalysisTimeout:
        code = "analysis_timeout"
        retryable = True

    except SourceAnalysisFailure:
        code = "analysis_failed"
        retryable = False

    except HTTPException:
        code = "authorization_failed"
        retryable = False

    except asyncio.CancelledError:
        raise

    # Keep the job boundary resilient to unexpected failures, record them, and
    # allow the worker loop to continue processing subsequent jobs.
    except Exception as error:  # noqa: BLE001
        logger.error(
            "Source job failed: %s",
            type(error).__name__,
        )

        code = "worker_interrupted"
        retryable = True

    await asyncio.to_thread(
        record_failure,
        engine,
        job,
        code,
        retryable,
    )

    return False


async def run_worker_iteration(engine, upload_lock):
    from backend.app.continuous.worker_guard import source_worker_guard

    if upload_lock.locked():
        return False

    async with upload_lock:
        with source_worker_guard(engine) as acquired:
            if not acquired:
                return False

            job = await asyncio.to_thread(claim, engine)

            if job is None:
                return False

            await process_source_job(engine, job)

            return True


async def source_job_worker(engine, upload_lock, poll_seconds=3):
    if poll_seconds <= 0:
        raise ValueError("Invalid polling interval")

    while True:
        try:
            await run_worker_iteration(engine, upload_lock)

        except asyncio.CancelledError:
            raise

        # This is the worker's top-level recovery boundary: log unexpected
        # failures and keep polling rather than silently terminating the task.
        except Exception as error:  # noqa: BLE001
            logger.error(
                "Background worker error: %s",
                type(error).__name__,
            )

        await asyncio.sleep(poll_seconds)
