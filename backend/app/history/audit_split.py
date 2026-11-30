import argparse
import json
import sqlite3
from pathlib import Path


PARTITIONS = ("train", "validation", "test")


def audit_historical_split(database, manifest):
    database = Path(database)
    manifest = Path(manifest)

    data = json.loads(manifest.read_text(encoding="utf-8"))

    if data.get("schema_version") != "1.1":
        raise ValueError("Unsupported split manifest version")

    report = {
        "schema_version": "1.0",
        "manifest": str(manifest),
        "database": str(database),
        "repositories": {},
        "errors": [],
        "warnings": [],
        "passed": False,
        "execution_performed": False,
    }

    with sqlite3.connect(database) as connection:
        connection.execute("""
            CREATE TEMP TABLE audit_assignments (
                project TEXT NOT NULL,
                commit_sha TEXT NOT NULL,
                partition TEXT NOT NULL,
                PRIMARY KEY(project, commit_sha)
            )
        """)

        for repository, partitions in data["repositories"].items():
            repository_report = {}

            for name in PARTITIONS:
                item = partitions[name]

                for sha in item["commit_shas"]:
                    try:
                        connection.execute(
                            """
                            INSERT INTO audit_assignments
                            VALUES (?, ?, ?)
                            """,
                            (repository, sha, name),
                        )
                    except sqlite3.IntegrityError:
                        report["errors"].append(
                            f"Duplicate commit assignment: {repository}/{sha}"
                        )

                repository_report[name] = {
                    "manifest_executions": item["test_executions"],
                    "manifest_failures": item["failures"],
                    "manifest_commits": item["commit_count"],
                }

            report["repositories"][repository] = repository_report

        missing = connection.execute("""
            SELECT COUNT(*)
            FROM ci_executions AS e
            LEFT JOIN audit_assignments AS a
                ON e.project = a.project
                AND e.commit_sha = a.commit_sha
            WHERE a.commit_sha IS NULL
        """).fetchone()[0]

        if missing:
            report["errors"].append(
                f"{missing} executions are not assigned to a partition"
            )

        unexpected = connection.execute("""
            SELECT COUNT(*)
            FROM audit_assignments AS a
            LEFT JOIN ci_executions AS e
                ON a.project = e.project
                AND a.commit_sha = e.commit_sha
            WHERE e.commit_sha IS NULL
        """).fetchone()[0]

        if unexpected:
            report["errors"].append(
                f"{unexpected} assigned commits do not exist in the database"
            )

        actual = connection.execute("""
            SELECT
                a.project,
                a.partition,
                COUNT(*) AS executions,
                SUM(e.failed) AS failures,
                COUNT(DISTINCT a.commit_sha) AS commits,
                MIN(e.observed_at),
                MAX(e.observed_at)
            FROM ci_executions AS e
            JOIN audit_assignments AS a
                ON e.project = a.project
                AND e.commit_sha = a.commit_sha
            GROUP BY a.project, a.partition
        """).fetchall()

        for row in actual:
            repository, partition = row[0], row[1]

            item = report["repositories"][repository][partition]

            item["actual_executions"] = row[2]
            item["actual_failures"] = row[3]
            item["actual_commits"] = row[4]
            item["earliest_observed_at"] = row[5]
            item["latest_observed_at"] = row[6]

            if item["manifest_executions"] != row[2]:
                report["errors"].append(
                    f"Execution count mismatch: {repository}/{partition}"
                )

            if item["manifest_failures"] != row[3]:
                report["errors"].append(
                    f"Failure count mismatch: {repository}/{partition}"
                )

            if item["manifest_commits"] != row[4]:
                report["errors"].append(
                    f"Commit count mismatch: {repository}/{partition}"
                )

            if row[4] < 5:
                report["warnings"].append(
                    f"Very few commits: {repository}/{partition}"
                )

            if row[3] < 10:
                report["warnings"].append(
                    f"Very few failed executions: {repository}/{partition}"
                )

        for repository, partitions in report["repositories"].items():
            train = partitions["train"]
            validation = partitions["validation"]
            test = partitions["test"]

            if not (
                train.get("latest_observed_at", "")
                < validation.get("earliest_observed_at", "")
            ):
                report["errors"].append(
                    f"Train/validation temporal overlap: {repository}"
                )

            if not (
                validation.get("latest_observed_at", "")
                < test.get("earliest_observed_at", "")
            ):
                report["errors"].append(
                    f"Validation/test temporal overlap: {repository}"
                )

    report["passed"] = not report["errors"]

    return report


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--database", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    report = audit_historical_split(
        args.database,
        args.manifest,
    )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))

    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
