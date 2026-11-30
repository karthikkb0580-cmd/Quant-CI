import argparse
import csv
import json
import math
import re
from collections import Counter
from datetime import datetime
from pathlib import Path


SHA_PATTERN = re.compile(r"^[0-9a-fA-F]{7,64}$")

REQUIRED_COLUMNS = {
    "project",
    "run_id",
    "timestamp",
    "commit_sha",
    "changed_files_text",
    "test_id",
    "failed",
    "duration_seconds",
}


def inspect_csv(path, max_rows=None):
    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(path)

    report = {
        "source": str(path),
        "rows_scanned": 0,
        "valid_rows": 0,
        "invalid_rows": 0,
        "failure_labels": Counter(),
        "issues": Counter(),
        "sample_errors": [],
        "execution_performed": False,
    }

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as handle:
        reader = csv.DictReader(handle)

        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"Missing required columns: {sorted(missing)}"
            )

        for line_number, row in enumerate(reader, start=2):
            if max_rows is not None and report["rows_scanned"] >= max_rows:
                break

            report["rows_scanned"] += 1
            issues = []

            if not row.get("project", "").strip():
                issues.append("missing_project")

            if not row.get("run_id", "").strip():
                issues.append("missing_run_id")

            if not row.get("test_id", "").strip():
                issues.append("missing_test_id")

            sha = row.get("commit_sha", "").strip()

            if not SHA_PATTERN.fullmatch(sha):
                issues.append("invalid_commit_sha")

            timestamp = row.get("timestamp", "").strip()

            try:
                parsed = datetime.fromisoformat(
                    timestamp.replace("Z", "+00:00")
                )

                if parsed.tzinfo is None:
                    issues.append("missing_timestamp_timezone")
            except ValueError:
                issues.append("invalid_timestamp")

            label = row.get("failed", "").strip()

            report["failure_labels"][label] += 1

            if label not in {"0", "1"}:
                issues.append("invalid_failure_label")

            duration = row.get("duration_seconds", "").strip()

            if duration:
                try:
                    value = float(duration)

                    if not math.isfinite(value) or value < 0:
                        issues.append("invalid_duration")
                except ValueError:
                    issues.append("invalid_duration")

            if issues:
                report["invalid_rows"] += 1

                for issue in issues:
                    report["issues"][issue] += 1

                if len(report["sample_errors"]) < 20:
                    report["sample_errors"].append({
                        "line": line_number,
                        "issues": issues,
                    })
            else:
                report["valid_rows"] += 1

    report["failure_labels"] = dict(report["failure_labels"])
    report["issues"] = dict(report["issues"])

    return report


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("source")
    parser.add_argument("--max-rows", type=int)
    parser.add_argument("--output")

    args = parser.parse_args()

    report = inspect_csv(args.source, args.max_rows)

    result = json.dumps(report, indent=2)

    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(result, encoding="utf-8")

    print(result)


if __name__ == "__main__":
    main()
