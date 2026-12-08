import asyncio
import sys

from backend.app.intelligence.source_executor import terminate_process


def test_process_termination():
    async def run():
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-c",
            "import time; time.sleep(60)",
        )

        await terminate_process(process)

        assert process.returncode is not None

    asyncio.run(run())


def test_completed_process_cleanup():
    async def run():
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-c",
            "print('completed')",
        )

        await process.wait()
        await terminate_process(process)

        assert process.returncode == 0

    asyncio.run(run())
