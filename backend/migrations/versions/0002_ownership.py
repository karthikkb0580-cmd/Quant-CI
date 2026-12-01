import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002_ownership"
down_revision = "0001_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "live_owners",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "live_repositories",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("live_owners.id"), nullable=False
        ),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("external_id", sa.String(100)),
        sa.Column("repository_owner", sa.String(100), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("url", sa.String(300), nullable=False),
        sa.Column("default_branch", sa.String(200), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("policy", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_ingested_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("id", "owner_id", name="uq_live_repository_owner"),
        sa.UniqueConstraint(
            "owner_id", "provider", "external_id", name="uq_live_external_repository"
        ),
        sa.UniqueConstraint("owner_id", "url", name="uq_live_owner_url"),
        sa.CheckConstraint(
            "status IN ('active', 'archived')", name="ck_live_repository_status"
        ),
        sa.CheckConstraint(
            "mode IN ('full', 'shadow', 'selective')", name="ck_live_repository_mode"
        ),
    )
    op.create_index(
        "ix_live_repositories_owner", "live_repositories", ["owner_id", "created_at"]
    )
    op.create_table(
        "live_credentials",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("live_owners.id"), nullable=False
        ),
        sa.Column("repository_id", sa.Uuid()),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("scopes", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("last_used_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["repository_id", "owner_id"],
            ["live_repositories.id", "live_repositories.owner_id"],
            name="fk_live_credential_repository_owner",
        ),
        sa.CheckConstraint("expires_at > created_at", name="ck_live_credential_expiry"),
    )
    op.create_index(
        "ix_live_credentials_repository",
        "live_credentials",
        ["repository_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("live_credentials")
    op.drop_table("live_repositories")
    op.drop_table("live_owners")
