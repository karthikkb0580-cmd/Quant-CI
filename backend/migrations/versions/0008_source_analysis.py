import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0008_source_analysis"
down_revision = "0007_github_oauth"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "live_repositories",
        sa.Column("source_analysis", JSONB(), nullable=True),
    )


def downgrade():
    op.drop_column("live_repositories", "source_analysis")
