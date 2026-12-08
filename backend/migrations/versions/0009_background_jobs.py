import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB


revision = "0009_background_jobs"
down_revision = "0008_source_analysis"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "live_background_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column(
            "credential_id",
            sa.Uuid(),
            sa.ForeignKey("live_credentials.id"),
            nullable=False,
        ),
        sa.Column("job_type", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("lease_token", sa.Uuid()),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column(
            "cancel_requested",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("error_code", sa.String(80)),
        sa.Column("result", JSONB()),
        sa.ForeignKeyConstraint(
            ["repository_id", "owner_id"],
            ["live_repositories.id", "live_repositories.owner_id"],
            name="fk_background_job_repository_owner",
        ),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed', 'cancelled')",
            name="ck_background_job_status",
        ),
        sa.CheckConstraint(
            "job_type IN ('source_analysis')",
            name="ck_background_job_type",
        ),
        sa.CheckConstraint(
            "attempts >= 0 AND max_attempts BETWEEN 1 AND 5 AND attempts <= max_attempts",
            name="ck_background_job_attempts",
        ),
        sa.CheckConstraint(
            "(status = 'running' AND lease_token IS NOT NULL AND lease_expires_at IS NOT NULL) OR "
            "(status <> 'running' AND lease_token IS NULL AND lease_expires_at IS NULL)",
            name="ck_background_job_lease",
        ),
        sa.CheckConstraint(
            "(status IN ('completed', 'failed', 'cancelled') AND completed_at IS NOT NULL) OR "
            "(status IN ('queued', 'running') AND completed_at IS NULL)",
            name="ck_background_job_completion",
        ),
    )

    op.create_index(
        "ix_background_job_queue",
        "live_background_jobs",
        ["status", "available_at", "created_at"],
    )

    op.create_index(
        "ix_background_job_owner",
        "live_background_jobs",
        ["owner_id", "created_at"],
    )

    op.create_index(
        "uq_background_job_active",
        "live_background_jobs",
        ["repository_id", "job_type"],
        unique=True,
        postgresql_where=sa.text("status IN ('queued', 'running')"),
    )


def downgrade():
    op.drop_table("live_background_jobs")
