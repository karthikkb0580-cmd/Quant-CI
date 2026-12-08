import asyncio
from unittest.mock import AsyncMock

from backend.app.continuous import source_job_worker as worker
from backend.app.continuous.job_submission import submit_source_job
from backend.app.continuous.worker_guard import source_worker_guard


def test_worker_iteration_empty_queue(postgres):
    assert not asyncio.run(
        worker.run_worker_iteration(
            postgres, asyncio.Lock()
        )
    )


def test_worker_iteration_busy_upload_lock(postgres):
    async def execute():
        lock = asyncio.Lock()

        async with lock:
            assert not await worker.run_worker_iteration(
                postgres, lock
            )

    asyncio.run(execute())


def test_worker_iteration_advisory_lock(postgres):
    with source_worker_guard(postgres) as acquired:
        assert acquired

        assert not asyncio.run(
            worker.run_worker_iteration(
                postgres, asyncio.Lock()
            )
        )


def test_worker_iteration_processes_job(postgres, identity, monkeypatch):
    principal, repository_id = identity

    with postgres.begin() as connection:
        job, _ = submit_source_job(
            connection, principal, repository_id
        )

    processor = AsyncMock(return_value=True)

    monkeypatch.setattr(
        worker, "process_source_job", processor
    )

    assert asyncio.run(
        worker.run_worker_iteration(
            postgres, asyncio.Lock()
        )
    )

    processor.assert_awaited_once()

    claimed = processor.await_args.args[1]

    assert claimed["id"] == job["id"]
    assert claimed["status"] == "running"


def test_invalid_worker_poll_interval(postgres):
    import pytest

    with pytest.raises(ValueError):
        asyncio.run(
            worker.source_job_worker(
                postgres,
                asyncio.Lock(),
                poll_seconds=0,
            )
        )
