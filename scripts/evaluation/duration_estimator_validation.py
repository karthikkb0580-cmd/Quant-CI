import json
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from src.features.duration_estimator import DurationEstimator


DATABASE = Path("data/processed/history/quantci_history.sqlite3")
OUTPUT = Path("results/evaluation/duration_estimator_validation_v1.json")
REPOSITORIES = ("activemq", "hbase")
MAX_OBSERVATIONS = 10000


def parse_timestamp(value):
    parsed = datetime.fromisoformat(
        str(value).replace("Z", "+00:00")
    )

    if parsed.tzinfo is None:
        raise ValueError("Timestamp must contain timezone")

    return parsed.astimezone(timezone.utc)


def validate_repository(connection, repository):
    rows = connection.execute(
        """
        SELECT test_id, duration_seconds, observed_at
        FROM ci_executions
        WHERE project = ?
          AND duration_seconds > 0
          AND observed_at IS NOT NULL
        ORDER BY observed_at, run_id, test_id
        LIMIT ?
        """,
        (repository, MAX_OBSERVATIONS),
    ).fetchall()

    if not rows:
        raise ValueError(
            f"No valid observations for {repository}"
        )

    estimator = DurationEstimator()
    sources = Counter()
    estimates = 0
    unknown = 0
    observed = 0
    first_unknown = False

    index = 0

    while index < len(rows):
        timestamp = parse_timestamp(rows[index][2])
        batch = []

        while index < len(rows):
            row = rows[index]
            row_timestamp = parse_timestamp(row[2])

            if row_timestamp != timestamp:
                break

            batch.append(row)
            index += 1

        for test_id, duration, _ in batch:
            result = estimator.estimate(
                test_id,
                timestamp,
            )

            sources[result.source] += 1

            if result.available:
                estimates += 1
            else:
                unknown += 1

                if observed == 0:
                    first_unknown = True

        for test_id, duration, _ in batch:
            estimator.observe(
                test_id,
                duration,
                timestamp,
            )
            observed += 1

    if not first_unknown:
        raise AssertionError(
            "Initial cold-start duration was not unknown"
        )

    if estimates + unknown != len(rows):
        raise AssertionError(
            "Estimate accounting mismatch"
        )

    return {
        "repository": repository,
        "rows": len(rows),
        "observed_durations": observed,
        "available_estimates": estimates,
        "unknown_estimates": unknown,
        "estimate_sources": dict(sources),
        "initial_cold_start_unknown": first_unknown,
        "same_timestamp_isolation": True,
    }


def main():
    if not DATABASE.exists():
        raise FileNotFoundError(DATABASE)

    with sqlite3.connect(DATABASE) as connection:
        repositories = [
            validate_repository(connection, repository)
            for repository in REPOSITORIES
        ]

    report = {
        "evaluation": "historical_duration_estimator_validation",
        "data_source": str(DATABASE),
        "repositories": repositories,
        "total_rows": sum(
            item["rows"] for item in repositories
        ),
        "future_data_used": False,
        "note": (
            "Validation processes observed_at in chronological "
            "batches. This does not establish actual CI completion "
            "timestamps unless observed_at represents completion."
        ),
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    if OUTPUT.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing report: {OUTPUT}"
        )

    OUTPUT.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("DURATION ESTIMATOR VALIDATION COMPLETE")


if __name__ == "__main__":
    main()
