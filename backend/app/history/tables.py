from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    Double,
    Identity,
    Index,
    Integer,
    MetaData,
    Table,
    Text,
    UniqueConstraint,
)

metadata = MetaData()

ci_executions = Table(
    "ci_executions",
    metadata,
    Column("id", BigInteger, Identity(), primary_key=True),
    Column("project", Text, nullable=False),
    Column("run_id", Text, nullable=False),
    Column("test_id", Text, nullable=False),
    Column("commit_sha", Text, nullable=False),
    Column("observed_at", Text, nullable=False),
    Column("changed_files_text", Text, nullable=False),
    Column("failed", Integer, nullable=False),
    Column("duration_seconds", Double),
    Column("source_file", Text, nullable=False),
    Column("source_line", Integer, nullable=False),
    CheckConstraint("failed IN (0, 1)", name="ck_ci_failed"),
    CheckConstraint(
        "duration_seconds >= 0 AND duration_seconds < 'Infinity'::double precision",
        name="ck_ci_duration",
    ),
    CheckConstraint("source_line > 0", name="ck_ci_source_line"),
    UniqueConstraint("project", "run_id", "test_id", name="uq_ci_project_run_test"),
    Index("ix_ci_project_commit_test", "project", "commit_sha", "test_id"),
    Index("ix_ci_project_test", "project", "test_id"),
    Index("ix_ci_observed_at", "observed_at"),
)

import_sources = Table(
    "import_sources",
    metadata,
    Column("source_sha256", Text, primary_key=True),
    Column("source_file", Text, nullable=False),
    Column("imported_rows", BigInteger, nullable=False),
    Column("imported_at", Text, nullable=False),
    CheckConstraint("imported_rows >= 0", name="ck_import_rows"),
)
