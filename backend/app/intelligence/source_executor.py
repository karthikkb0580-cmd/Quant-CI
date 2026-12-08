import asyncio
import json
import os
import signal
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


class SourceAnalysisTimeout(Exception):
    pass


class SourceAnalysisFailure(Exception):
    pass


async def terminate_process(process):
    if process.returncode is not None:
        return

    if os.name == "nt":
        killer = await asyncio.create_subprocess_exec(
            "taskkill",
            "/PID",
            str(process.pid),
            "/T",
            "/F",
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        await killer.wait()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    if process.returncode is None:
        try:
            process.kill()
        except ProcessLookupError:
            pass

    await process.wait()


async def execute_source_analysis(url, timeout=210):
    with TemporaryDirectory(prefix="quantci-worker-") as folder:
        output = Path(folder) / "report.json"

        environment = os.environ.copy()
        environment.update({
            "TMP": folder,
            "TEMP": folder,
            "TMPDIR": folder,
        })
        options = {"env": environment}

        if os.name == "nt":
            options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            options["start_new_session"] = True

        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "backend.app.intelligence.source_worker",
            url,
            str(output),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            **options,
        )

        try:
            await asyncio.wait_for(
                process.wait(),
                timeout=timeout,
            )
        except TimeoutError:
            await terminate_process(process)
            raise SourceAnalysisTimeout(
                "Repository analysis exceeded its execution time limit."
            ) from None
        except asyncio.CancelledError:
            await terminate_process(process)
            raise

        if process.returncode != 0 or not output.is_file():
            raise SourceAnalysisFailure(
                "Repository source analysis could not be completed."
            )

        try:
            report = json.loads(
                output.read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            raise SourceAnalysisFailure(
                "Invalid source analysis output."
            ) from None

        if not isinstance(report, dict) or not report.get("commit_sha"):
            raise SourceAnalysisFailure(
                "Incomplete source analysis output."
            )

        return report
