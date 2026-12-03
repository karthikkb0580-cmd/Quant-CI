import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0006_collections"
down_revision = "0005_run_reference"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("live_runs", "exit_code", existing_type=sa.Integer(), nullable=True)
    op.drop_constraint("ck_live_run_mode", "live_runs", type_="check")
    op.create_check_constraint(
        "ck_live_run_mode",
        "live_runs",
        "mode IN ('full', 'shadow', 'selective', 'unknown')",
    )
    op.create_table(
        "live_collections",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column(
            "repository_id",
            sa.Uuid,
            sa.ForeignKey("live_repositories.id"),
            nullable=False,
        ),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("options", JSONB, nullable=False),
        sa.Column("checkpoint", JSONB, nullable=False),
        sa.Column("summary", JSONB, nullable=False),
        sa.Column("cancel_requested", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("error_code", sa.String(50)),
    )
    op.create_index(
        "ix_live_collection_repository",
        "live_collections",
        ["repository_id", "created_at"],
    )
    op.add_column("live_repositories", sa.Column("github_metadata", JSONB))
    op.add_column(
        "live_runs",
        sa.Column(
            "source_type",
            sa.String(40),
            nullable=False,
            server_default="live_ci_report",
        ),
    )
    op.add_column("live_runs", sa.Column("source_metadata", JSONB))


def downgrade():
    raise RuntimeError(
        "Restore a verified backup to reverse this additive history migration"
    )
