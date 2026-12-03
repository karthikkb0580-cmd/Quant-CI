from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, String, Table, Uuid
from sqlalchemy.dialects.postgresql import JSONB

from backend.app.continuous.tables import metadata

collections = Table(
    "live_collections",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("repository_id", Uuid, ForeignKey("live_repositories.id"), nullable=False),
    Column("status", String(50), nullable=False),
    Column("options", JSONB, nullable=False),
    Column("checkpoint", JSONB, nullable=False),
    Column("summary", JSONB, nullable=False),
    Column("cancel_requested", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("error_code", String(50)),
    Index("ix_live_collection_repository", "repository_id", "created_at"),
)
