import sqlalchemy as sa
from alembic import op

revision = "0007_github_oauth"
down_revision = "0006_collections"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "live_github_identities",
        sa.Column(
            "github_user_id",
            sa.BigInteger(),
            primary_key=True,
            autoincrement=False,
        ),
        sa.Column(
            "owner_id",
            sa.Uuid(),
            sa.ForeignKey("live_owners.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "github_login",
            sa.String(100),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
    )


def downgrade():
    raise RuntimeError("Restore a verified backup to reverse the identity migration")
