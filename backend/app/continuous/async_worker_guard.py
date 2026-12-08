import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from backend.app.continuous.worker_guard import source_worker_guard


@asynccontextmanager
async def async_source_worker_guard(engine):
    loop = asyncio.get_running_loop()
    executor = ThreadPoolExecutor(max_workers=1)
    guard = source_worker_guard(engine)

    entered = False

    try:
        future = loop.run_in_executor(executor, guard.__enter__)

        try:
            acquired = await asyncio.shield(future)
            entered = True

        except asyncio.CancelledError:
            await future
            entered = True
            raise

        yield acquired

    finally:
        try:
            if entered:
                future = loop.run_in_executor(
                    executor,
                    guard.__exit__,
                    None,
                    None,
                    None,
                )

                try:
                    await asyncio.shield(future)

                except asyncio.CancelledError:
                    await future
                    raise

        finally:
            executor.shutdown(wait=False)
