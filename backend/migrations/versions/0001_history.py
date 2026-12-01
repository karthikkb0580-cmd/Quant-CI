"""Create the historical execution store."""

import sqlalchemy as sa
from alembic import op

revision = "0001_history"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ci_executions",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("project", sa.Text(), nullable=False),
        sa.Column("run_id", sa.Text(), nullable=False),
        sa.Column("test_id", sa.Text(), nullable=False),
        sa.Column("commit_sha", sa.Text(), nullable=False),
        sa.Column("observed_at", sa.Text(), nullable=False),
        sa.Column("changed_files_text", sa.Text(), nullable=False),
        sa.Column("failed", sa.Integer(), nullable=False),
        sa.Column("duration_seconds", sa.Double()),
        sa.Column("source_file", sa.Text(), nullable=False),
        sa.Column("source_line", sa.Integer(), nullable=False),
        sa.CheckConstraint("failed IN (0, 1)", name="ck_ci_failed"),
        sa.CheckConstraint(
            "duration_seconds >= 0 AND duration_seconds < 'Infinity'::double precision",
            name="ck_ci_duration",
        ),
        sa.CheckConstraint("source_line > 0", name="ck_ci_source_line"),
        sa.UniqueConstraint(
            "project", "run_id", "test_id", name="uq_ci_project_run_test"
        ),
    )
    op.create_index(
        "ix_ci_project_commit_test",
        "ci_executions",
        ["project", "commit_sha", "test_id"],
    )
    op.create_index("ix_ci_project_test", "ci_executions", ["project", "test_id"])
    op.create_index("ix_ci_observed_at", "ci_executions", ["observed_at"])
    op.create_table(
        "import_sources",
        sa.Column("source_sha256", sa.Text(), primary_key=True),
        sa.Column("source_file", sa.Text(), nullable=False),
        sa.Column("imported_rows", sa.BigInteger(), nullable=False),
        sa.Column("imported_at", sa.Text(), nullable=False),
        sa.CheckConstraint("imported_rows >= 0", name="ck_import_rows"),
    )


def downgrade():
    op.drop_table("import_sources")
    op.drop_table("ci_executions")
