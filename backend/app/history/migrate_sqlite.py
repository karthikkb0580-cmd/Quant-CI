import argparse
import hashlib
import json
import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import psycopg
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database import create_postgres_engine, database_url

TABLE_COLUMNS = {
    "ci_executions": (
        "id",
        "project",
        "run_id",
        "test_id",
        "commit_sha",
        "observed_at",
        "changed_files_text",
        "failed",
        "duration_seconds",
        "source_file",
        "source_line",
    ),
    "import_sources": ("source_sha256", "source_file", "imported_rows", "imported_at"),
}
logger = logging.getLogger(__name__)


def row_digest(rows):
    digest = hashlib.sha256()
    count = 0
    for row in rows:
        digest.update(
            json.dumps(list(row), ensure_ascii=True, separators=(",", ":")).encode()
        )
        digest.update(b"\n")
        count += 1
    return count, digest.hexdigest()


def verify_copy(source, destination):
    counts = {}
    for table, columns in TABLE_COLUMNS.items():
        query = f"SELECT {', '.join(columns)} FROM {table} ORDER BY {columns[0]}"
        source_count, source_digest = row_digest(source.execute(query))
        with destination.execution_options(yield_per=5000).execute(text(query)) as rows:
            target_count, target_digest = row_digest(rows)
        if source_count != target_count or source_digest != target_digest:
            raise ValueError(
                f"Verification failed for {table}; transaction rolled back"
            )
        counts[table] = source_count

    query = (
        "SELECT project, COUNT(*) FROM ci_executions GROUP BY project ORDER BY project"
    )
    source_projects = dict(source.execute(query).fetchall())
    target_projects = dict(destination.execute(text(query)).fetchall())
    if source_projects != target_projects:
        raise ValueError("Per-project row counts differ; transaction rolled back")
    return {"tables": counts, "projects": source_projects}


def migrate_sqlite(
    source_path, engine, batch_size=5000, expected_rows=None, verify_only=False
):
    if batch_size < 1 or batch_size > 100000:
        raise ValueError("Batch size must be between 1 and 100000")
    if engine.dialect.name != "postgresql":
        raise ValueError("The destination must be PostgreSQL")
    source_path = Path(source_path).resolve(strict=True)
    with closing(
        sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)
    ) as source:
        source.execute("BEGIN")
        count = source.execute("SELECT COUNT(*) FROM ci_executions").fetchone()[0]
        if expected_rows is not None and count != expected_rows:
            raise ValueError(f"Expected {expected_rows} source rows, found {count}")

        with engine.begin() as destination:
            # The one-time transfer needs more time than a normal API request.
            destination.execute(text("SET LOCAL statement_timeout = '15min'"))
            destination.execute(
                text("SET LOCAL idle_in_transaction_session_timeout = '15min'")
            )
            destination.execute(text("SET LOCAL lock_timeout = '10s'"))
            destination.execute(
                text("LOCK TABLE ci_executions, import_sources IN EXCLUSIVE MODE")
            )
            if not verify_only:
                for table in TABLE_COLUMNS:
                    if destination.execute(
                        text(f"SELECT EXISTS (SELECT 1 FROM {table})")
                    ).scalar_one():
                        raise ValueError(
                            "Destination is not empty; use --verify-only to check an existing copy"
                        )

                raw = destination.connection.driver_connection
                with raw.cursor() as cursor:
                    for table, columns in TABLE_COLUMNS.items():
                        names = ", ".join(columns)
                        rows = source.execute(
                            f"SELECT {names} FROM {table} ORDER BY {columns[0]}"
                        )
                        copied = 0
                        with cursor.copy(f"COPY {table} ({names}) FROM STDIN") as copy:
                            while batch := rows.fetchmany(batch_size):
                                for row in batch:
                                    copy.write_row(row)
                                copied += len(batch)
                        logger.info(
                            json.dumps(
                                {
                                    "event": "table_copied",
                                    "table": table,
                                    "rows": copied,
                                }
                            )
                        )

            report = verify_copy(source, destination)
            if not verify_only:
                destination.execute(
                    text(
                        "SELECT setval(pg_get_serial_sequence('ci_executions', 'id'), "
                        "COALESCE(MAX(id), 1), COUNT(*) > 0) FROM ci_executions"
                    )
                )

        return {"status": "verified" if verify_only else "migrated", **report}


def main():
    parser = argparse.ArgumentParser(
        description="Copy SQLite history into an empty PostgreSQL schema"
    )
    parser.add_argument(
        "--source", default="data/processed/history/quantci_history.sqlite3"
    )
    parser.add_argument("--batch-size", type=int, default=5000)
    parser.add_argument("--expected-rows", type=int, default=706691)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    engine = None
    try:
        url = database_url()
        if not url:
            raise ValueError("Set DATABASE_URL before migrating")
        engine = create_postgres_engine(url)
        report = migrate_sqlite(
            args.source,
            engine,
            args.batch_size,
            args.expected_rows,
            args.verify_only,
        )
        print(json.dumps(report, indent=2))
    except OSError, ValueError, sqlite3.Error, SQLAlchemyError, psycopg.Error:
        # Driver messages can contain credentials, SQL parameters, or source data.
        logger.error(
            json.dumps(
                {
                    "event": "migration_failed",
                    "message": (
                        "Check source row count, DATABASE_URL, Alembic revision, and whether the destination is empty. "
                        "Use --verify-only for a previously migrated database. No source data was modified."
                    ),
                }
            )
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
