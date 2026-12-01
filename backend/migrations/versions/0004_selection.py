import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004_selection"
down_revision = "0003_ingestion"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "live_optimizations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("selected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("budget_seconds", sa.Double(), nullable=False),
        sa.Column("algorithm", sa.String(length=40), nullable=False),
        sa.Column("estimator", sa.String(length=40), nullable=False),
        sa.Column("solver_seconds", sa.Double(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False),
        sa.Column("execution_mode", sa.String(length=20), nullable=False),
        sa.Column("candidate_count", sa.Integer(), nullable=False),
        sa.Column("selected_count", sa.Integer(), nullable=False),
        sa.Column("estimated_duration", sa.Double(), nullable=True),
        sa.Column("objective", sa.Double(), nullable=False),
        sa.Column("response", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.CheckConstraint(
            "budget_seconds >= 0 AND budget_seconds < 'Infinity'::double precision",
            name="ck_live_optimization_budget",
        ),
        sa.ForeignKeyConstraint(
            ["repository_id"],
            ["live_repositories.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "id", "repository_id", name="uq_live_optimization_repository"
        ),
    )
    op.create_index(
        "ix_live_optimization_history",
        "live_optimizations",
        ["repository_id", "selected_at"],
        unique=False,
    )
    op.create_table(
        "live_selections",
        sa.Column("optimization_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_id", sa.String(length=1024), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("test_case_id", sa.Uuid(), nullable=True),
        sa.Column("risk", sa.Double(), nullable=False),
        sa.Column("estimated_duration", sa.Double(), nullable=True),
        sa.Column("rank", sa.Integer(), nullable=True),
        sa.Column("selected", sa.Boolean(), nullable=False),
        sa.Column("mandatory", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.String(length=200), nullable=False),
        sa.ForeignKeyConstraint(
            ["optimization_id", "repository_id"],
            ["live_optimizations.id", "live_optimizations.repository_id"],
            name="fk_live_selection_optimization",
        ),
        sa.ForeignKeyConstraint(
            ["repository_id"],
            ["live_repositories.id"],
        ),
        sa.ForeignKeyConstraint(
            ["test_case_id", "repository_id"],
            ["live_test_cases.id", "live_test_cases.repository_id"],
            name="fk_live_selection_test",
        ),
        sa.PrimaryKeyConstraint("optimization_id", "canonical_id"),
    )


def downgrade() -> None:
    op.drop_table("live_selections")
    op.drop_table("live_optimizations")
