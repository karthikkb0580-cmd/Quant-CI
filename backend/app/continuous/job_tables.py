from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Table,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB

from backend.app.continuous.tables import metadata


background_jobs = Table(
    "live_background_jobs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("owner_id", Uuid, nullable=False),
    Column("repository_id", Uuid, nullable=False),
    Column(
        "credential_id",
        Uuid,
        ForeignKey("live_credentials.id"),
        nullable=False,
    ),
    Column("job_type", String(40), nullable=False),
    Column("status", String(20), nullable=False),
    Column("attempts", Integer, nullable=False, server_default="0"),
    Column("max_attempts", Integer, nullable=False, server_default="3"),
    Column("lease_token", Uuid),
    Column("lease_expires_at", DateTime(timezone=True)),
    Column("available_at", DateTime(timezone=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True)),
    Column("cancel_requested", Boolean, nullable=False, server_default=text("false")),
    Column("error_code", String(80)),
    Column("result", JSONB),
    ForeignKeyConstraint(
        ["repository_id", "owner_id"],
        ["live_repositories.id", "live_repositories.owner_id"],
        name="fk_background_job_repository_owner",
    ),
    CheckConstraint(
        "status IN ('queued', 'running', 'completed', 'failed', 'cancelled')",
        name="ck_background_job_status",
    ),
    CheckConstraint(
        "job_type IN ('source_analysis')",
        name="ck_background_job_type",
    ),
    CheckConstraint(
        "attempts >= 0 AND max_attempts BETWEEN 1 AND 5 AND attempts <= max_attempts",
        name="ck_background_job_attempts",
    ),
    CheckConstraint(
        "(status = 'running' AND lease_token IS NOT NULL AND lease_expires_at IS NOT NULL) OR "
        "(status <> 'running' AND lease_token IS NULL AND lease_expires_at IS NULL)",
        name="ck_background_job_lease",
    ),
    CheckConstraint(
        "(status IN ('completed', 'failed', 'cancelled') AND completed_at IS NOT NULL) OR "
        "(status IN ('queued', 'running') AND completed_at IS NULL)",
        name="ck_background_job_completion",
    ),
    Index(
        "ix_background_job_queue",
        "status",
        "available_at",
        "created_at",
    ),
    Index(
        "ix_background_job_owner",
        "owner_id",
        "created_at",
    ),
    Index(
        "uq_background_job_active",
        "repository_id",
        "job_type",
        unique=True,
        postgresql_where=text("status IN ('queued', 'running')"),
    ),
)
