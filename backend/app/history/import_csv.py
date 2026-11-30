import argparse
import csv
import hashlib
import json
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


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


def initialize_database(connection):
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS ci_executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project TEXT NOT NULL,
            run_id TEXT NOT NULL,
            test_id TEXT NOT NULL,
            commit_sha TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            changed_files_text TEXT NOT NULL,
            failed INTEGER NOT NULL CHECK (failed IN (0, 1)),
            duration_seconds REAL,
            source_file TEXT NOT NULL,
            source_line INTEGER NOT NULL,
            UNIQUE(project, run_id, test_id)
        );

        CREATE INDEX IF NOT EXISTS idx_ci_project_run
        ON ci_executions(project, run_id);

        CREATE INDEX IF NOT EXISTS idx_ci_observed_at
        ON ci_executions(observed_at);

        CREATE TABLE IF NOT EXISTS import_sources (
            source_sha256 TEXT PRIMARY KEY,
            source_file TEXT NOT NULL,
            imported_rows INTEGER NOT NULL,
            imported_at TEXT NOT NULL
        );
    """)


def calculate_sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)

    return digest.hexdigest()


def parse_row(row, source_file, line_number):
    project = row["project"].strip()
    run_id = row["run_id"].strip()
    test_id = row["test_id"].strip()
    commit_sha = row["commit_sha"].strip().lower()

    if not project or not run_id or not test_id:
        raise ValueError("Missing required identifier")

    timestamp = datetime.fromisoformat(
        row["timestamp"].strip().replace("Z", "+00:00")
    )

    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("Timestamp must contain timezone")

    observed_at = timestamp.astimezone(timezone.utc).isoformat()

    label = row["failed"].strip()

    if label not in {"0", "1"}:
        raise ValueError("Invalid failure label")

    duration_raw = row["duration_seconds"].strip()

    duration = None

    if duration_raw:
        duration = float(duration_raw)

        if not math.isfinite(duration) or duration < 0:
            raise ValueError("Invalid duration")

    return (
        project,
        run_id,
        test_id,
        commit_sha,
        observed_at,
        row["changed_files_text"],
        int(label),
        duration,
        source_file,
        line_number,
    )


def import_csv(source, database, batch_size=5000):
    source = Path(source).resolve()
    database = Path(database).resolve()

    if source == database:
        raise ValueError("Source and database paths must differ")

    if batch_size < 1:
        raise ValueError("Batch size must be positive")

    if not source.is_file():
        raise FileNotFoundError(source)

    database.parent.mkdir(parents=True, exist_ok=True)

    source_hash = calculate_sha256(source)

    connection = sqlite3.connect(database)

    try:
        initialize_database(connection)

        existing = connection.execute(
            "SELECT imported_rows FROM import_sources WHERE source_sha256 = ?",
            (source_hash,),
        ).fetchone()

        if existing:
            return {
                "source": str(source),
                "database": str(database),
                "status": "already_imported",
                "imported_rows": existing[0],
                "execution_performed": False,
            }

        with source.open(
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

            batch = []
            count = 0

            connection.execute("BEGIN")

            try:
                for line_number, row in enumerate(reader, start=2):
                    batch.append(
                        parse_row(row, str(source), line_number)
                    )

                    if len(batch) >= batch_size:
                        connection.executemany(
                            """
                            INSERT INTO ci_executions (
                                project,
                                run_id,
                                test_id,
                                commit_sha,
                                observed_at,
                                changed_files_text,
                                failed,
                                duration_seconds,
                                source_file,
                                source_line
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            batch,
                        )

                        count += len(batch)
                        batch.clear()

                if batch:
                    connection.executemany(
                        """
                        INSERT INTO ci_executions (
                            project,
                            run_id,
                            test_id,
                            commit_sha,
                            observed_at,
                            changed_files_text,
                            failed,
                            duration_seconds,
                            source_file,
                            source_line
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        batch,
                    )

                    count += len(batch)

                connection.execute(
                    """
                    INSERT INTO import_sources (
                        source_sha256,
                        source_file,
                        imported_rows,
                        imported_at
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        source_hash,
                        str(source),
                        count,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )

                connection.commit()

            except Exception:
                connection.rollback()
                raise

        return {
            "source": str(source),
            "database": str(database),
            "status": "imported",
            "imported_rows": count,
            "source_sha256": source_hash,
            "execution_performed": False,
        }

    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("source")
    parser.add_argument("--database", required=True)
    parser.add_argument("--batch-size", type=int, default=5000)

    args = parser.parse_args()

    result = import_csv(
        args.source,
        args.database,
        args.batch_size,
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
