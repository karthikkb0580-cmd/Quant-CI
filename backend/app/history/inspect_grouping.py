import argparse
import csv
import json
import sqlite3
import tempfile
from pathlib import Path


def inspect_grouping(source):
    source = Path(source)

    with tempfile.TemporaryDirectory(prefix="quantci_grouping_") as directory:
        connection = sqlite3.connect(str(Path(directory) / "grouping.sqlite3"))

        connection.execute("""
            CREATE TABLE observations (
                project TEXT NOT NULL,
                run_id TEXT NOT NULL,
                test_id TEXT NOT NULL,
                commit_sha TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                changed_files_text TEXT NOT NULL
            )
        """)

        rows = 0

        with source.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as handle:
            reader = csv.DictReader(handle)

            batch = []

            for row in reader:
                batch.append(
                    (
                        row["project"],
                        row["run_id"],
                        row["test_id"],
                        row["commit_sha"],
                        row["timestamp"],
                        row["changed_files_text"],
                    )
                )

                rows += 1

                if len(batch) >= 5000:
                    connection.executemany(
                        "INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?)",
                        batch,
                    )
                    batch.clear()

            if batch:
                connection.executemany(
                    "INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?)",
                    batch,
                )

        connection.commit()

        summary = connection.execute("""
            SELECT
                COUNT(*),
                SUM(CASE WHEN commit_count > 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN timestamp_count > 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN files_count > 1 THEN 1 ELSE 0 END)
            FROM (
                SELECT
                    project,
                    run_id,
                    COUNT(DISTINCT commit_sha) AS commit_count,
                    COUNT(DISTINCT timestamp) AS timestamp_count,
                    COUNT(DISTINCT changed_files_text) AS files_count
                FROM observations
                GROUP BY project, run_id
            )
        """).fetchone()

        duplicates = connection.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT project, run_id, test_id
                FROM observations
                GROUP BY project, run_id, test_id
                HAVING COUNT(*) > 1
            )
        """).fetchone()[0]

        report = {
            "source": str(source),
            "rows_scanned": rows,
            "execution_groups": summary[0],
            "groups_with_multiple_commits": summary[1] or 0,
            "groups_with_multiple_timestamps": summary[2] or 0,
            "groups_with_multiple_changed_file_values": summary[3] or 0,
            "duplicate_execution_keys": duplicates,
            "execution_performed": False,
        }

        connection.close()

        return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("--output")
    args = parser.parse_args()

    report = inspect_grouping(args.source)
    result = json.dumps(report, indent=2)

    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(result, encoding="utf-8")

    print(result)


if __name__ == "__main__":
    main()
