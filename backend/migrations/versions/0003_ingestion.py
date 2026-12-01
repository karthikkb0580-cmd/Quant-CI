import sqlalchemy as sa
from alembic import op

revision = "0003_ingestion"
down_revision = "0002_ownership"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "live_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=200), nullable=False),
        sa.Column("workflow_attempt", sa.Integer(), nullable=False),
        sa.Column("job", sa.String(length=200), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("branch", sa.String(length=200), nullable=False),
        sa.Column("pull_request", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False),
        sa.Column("exit_code", sa.Integer(), nullable=False),
        sa.Column("expected_tests", sa.Integer(), nullable=True),
        sa.Column("complete", sa.Boolean(), nullable=False),
        sa.Column("optimization_id", sa.Uuid(), nullable=True),
        sa.CheckConstraint(
            "mode IN ('full', 'shadow', 'selective')", name="ck_live_run_mode"
        ),
        sa.CheckConstraint("completed_at >= started_at", name="ck_live_run_times"),
        sa.CheckConstraint("expected_tests >= 0", name="ck_live_expected_tests"),
        sa.CheckConstraint("workflow_attempt > 0", name="ck_live_run_attempt"),
        sa.ForeignKeyConstraint(
            ["repository_id"],
            ["live_repositories.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "repository_id", name="uq_live_run_repository"),
        sa.UniqueConstraint(
            "repository_id",
            "external_id",
            "workflow_attempt",
            "job",
            name="uq_live_run_identity",
        ),
    )
    op.create_index(
        "ix_live_runs_history",
        "live_runs",
        ["repository_id", "completed_at", "received_at"],
        unique=False,
    )
    op.create_table(
        "live_test_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("framework", sa.String(length=30), nullable=False),
        sa.Column("canonical_id", sa.String(length=1024), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=True),
        sa.Column("class_name", sa.String(length=512), nullable=True),
        sa.Column("name", sa.String(length=512), nullable=False),
        sa.Column("parameter_id", sa.String(length=512), nullable=True),
        sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("critical", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["repository_id"],
            ["live_repositories.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "repository_id", name="uq_live_test_repository"),
        sa.UniqueConstraint(
            "repository_id", "canonical_id", name="uq_live_test_identity"
        ),
    )
    op.create_table(
        "live_receipts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("report_key", sa.String(length=200), nullable=False),
        sa.Column("checksum", sa.String(length=64), nullable=False),
        sa.Column("metadata_checksum", sa.String(length=64), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["repository_id"],
            ["live_repositories.id"],
        ),
        sa.ForeignKeyConstraint(
            ["run_id", "repository_id"],
            ["live_runs.id", "live_runs.repository_id"],
            name="fk_live_receipt_run",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "repository_id", name="uq_live_receipt_repository"),
        sa.UniqueConstraint("run_id", "checksum", name="uq_live_report_checksum"),
        sa.UniqueConstraint("run_id", "report_key", name="uq_live_report_identity"),
    )
    op.create_table(
        "live_executions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("test_case_id", sa.Uuid(), nullable=False),
        sa.Column("receipt_id", sa.Uuid(), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("duration_seconds", sa.Double(), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "duration_seconds >= 0 AND duration_seconds < 'Infinity'::double precision",
            name="ck_live_execution_duration",
        ),
        sa.CheckConstraint(
            "status IN ('passed', 'failed', 'error', 'skipped', 'unknown')",
            name="ck_live_execution_status",
        ),
        sa.CheckConstraint("attempt > 0", name="ck_live_execution_attempt"),
        sa.ForeignKeyConstraint(
            ["receipt_id", "repository_id"],
            ["live_receipts.id", "live_receipts.repository_id"],
            name="fk_live_execution_receipt",
        ),
        sa.ForeignKeyConstraint(
            ["repository_id"],
            ["live_repositories.id"],
        ),
        sa.ForeignKeyConstraint(
            ["run_id", "repository_id"],
            ["live_runs.id", "live_runs.repository_id"],
            name="fk_live_execution_run",
        ),
        sa.ForeignKeyConstraint(
            ["test_case_id", "repository_id"],
            ["live_test_cases.id", "live_test_cases.repository_id"],
            name="fk_live_execution_test",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "run_id", "test_case_id", "attempt", name="uq_live_execution_attempt"
        ),
    )
    op.create_index(
        "ix_live_execution_history",
        "live_executions",
        ["repository_id", "test_case_id", "observed_at", "available_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("live_executions")
    op.drop_table("live_receipts")
    op.drop_table("live_test_cases")
    op.drop_table("live_runs")
