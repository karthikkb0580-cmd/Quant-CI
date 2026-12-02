from alembic import op

revision = "0005_run_reference"
down_revision = "0004_selection"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_foreign_key(
        "fk_live_run_optimization",
        "live_runs",
        "live_optimizations",
        ["optimization_id", "repository_id"],
        ["id", "repository_id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_live_run_optimization", "live_runs", type_="foreignkey")
