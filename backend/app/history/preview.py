import csv
import io
import statistics
from collections import defaultdict

from backend.app.history.import_csv import REQUIRED_COLUMNS, parse_row
from backend.app.history.schemas import SHA_PATTERN

MAX_CSV_ROWS = 50_000


def preview_history(content):
    reader = csv.DictReader(
        io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True
    )
    fields = reader.fieldnames or []
    if len(fields) != len(set(fields)) or not REQUIRED_COLUMNS <= set(fields):
        raise ValueError("CSV must contain each required column exactly once")
    projects = defaultdict(lambda: {"tests": {}, "durations": [], "executions": 0})
    seen = set()
    for count, row in enumerate(reader, start=1):
        if count > MAX_CSV_ROWS:
            raise ValueError("CSV exceeds the 50,000 row preview limit")
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"Malformed CSV row at line {reader.line_num}")
        project, run, test, commit, _, _, failed, duration, _, _ = parse_row(
            row, "upload.csv", reader.line_num
        )
        if (
            len(project) > 256
            or len(run) > 256
            or len(test) > 1024
            or not SHA_PATTERN.fullmatch(commit)
        ):
            raise ValueError(
                f"Invalid identifier or commit SHA at line {reader.line_num}"
            )
        key = (project, run, test)
        if key in seen:
            raise ValueError(f"Duplicate project/run/test at line {reader.line_num}")
        seen.add(key)
        history = projects[project]
        entry = history["tests"].setdefault(
            test, {"executions": 0, "failures": 0, "durations": []}
        )
        entry["executions"] += 1
        entry["failures"] += failed
        history["executions"] += 1
        if duration is not None and duration > 0:
            entry["durations"].append(duration)
            history["durations"].append(duration)
    if not seen:
        raise ValueError("CSV has no execution records")
    result = []
    for name, history in sorted(projects.items()):
        if not history["durations"]:
            raise ValueError(f"Project {name} needs at least one positive duration")
        if len(history["tests"]) > 10000:
            raise ValueError("A project cannot have more than 10,000 candidate tests")
        fallback = statistics.median(history["durations"])
        result.append(
            {
                "name": name,
                "execution_count": history["executions"],
                "candidates": [
                    {
                        "test_id": test_id,
                        "risk_score": (entry["failures"] + 1)
                        / (entry["executions"] + 2),
                        "estimated_duration": statistics.mean(entry["durations"])
                        if entry["durations"]
                        else fallback,
                        "historical_executions": entry["executions"],
                    }
                    for test_id, entry in sorted(history["tests"].items())
                ],
            }
        )
    return {"projects": result, "execution_count": len(seen), "stored": False}
