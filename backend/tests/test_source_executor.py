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


def test_source_analysis_timeout(monkeypatch):
    import pytest

    from backend.app.intelligence import source_executor

    original = asyncio.create_subprocess_exec

    async def spawn(*args, **kwargs):
        if args[0] == sys.executable:
            return await original(
                sys.executable,
                "-c",
                "import time; time.sleep(60)",
                **kwargs,
            )

        return await original(*args, **kwargs)

    monkeypatch.setattr(
        source_executor.asyncio,
        "create_subprocess_exec",
        spawn,
    )

    with pytest.raises(source_executor.SourceAnalysisTimeout):
        asyncio.run(
            source_executor.execute_source_analysis(
                "https://github.com/psf/requests",
                timeout=0.2,
            )
        )
