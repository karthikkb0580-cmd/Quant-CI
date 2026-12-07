from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Double,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData()

optimizations = Table(
    "live_optimizations",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("repository_id", Uuid, ForeignKey("live_repositories.id"), nullable=False),
    Column("commit_sha", String(64), nullable=False),
    Column("selected_at", DateTime(timezone=True), nullable=False),
    Column("budget_seconds", Double, nullable=False),
    Column("algorithm", String(40), nullable=False),
    Column("estimator", String(40), nullable=False),
    Column("solver_seconds", Double, nullable=False),
    Column("status", String(40), nullable=False),
    Column("mode", String(20), nullable=False),
    Column("execution_mode", String(20), nullable=False),
    Column("candidate_count", Integer, nullable=False),
    Column("selected_count", Integer, nullable=False),
    Column("estimated_duration", Double),
    Column("objective", Double, nullable=False),
    Column("response", JSONB, nullable=False),
    UniqueConstraint("id", "repository_id", name="uq_live_optimization_repository"),
    CheckConstraint(
        "budget_seconds >= 0 AND budget_seconds < 'Infinity'::double precision",
        name="ck_live_optimization_budget",
    ),
    Index("ix_live_optimization_history", "repository_id", "selected_at"),
)

selections = Table(
    "live_selections",
    metadata,
    Column("optimization_id", Uuid, primary_key=True),
    Column("canonical_id", String(1024), primary_key=True),
    Column("repository_id", Uuid, ForeignKey("live_repositories.id"), nullable=False),
    Column("test_case_id", Uuid),
    Column("risk", Double, nullable=False),
    Column("estimated_duration", Double),
    Column("rank", Integer),
    Column("selected", Boolean, nullable=False),
    Column("mandatory", Boolean, nullable=False),
    Column("reason", String(200), nullable=False),
    ForeignKeyConstraint(
        ["optimization_id", "repository_id"],
        ["live_optimizations.id", "live_optimizations.repository_id"],
        name="fk_live_selection_optimization",
    ),
    ForeignKeyConstraint(
        ["test_case_id", "repository_id"],
        ["live_test_cases.id", "live_test_cases.repository_id"],
        name="fk_live_selection_test",
    ),
)

owners = Table(
    "live_owners",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", String(200), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

repositories = Table(
    "live_repositories",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("owner_id", Uuid, ForeignKey("live_owners.id"), nullable=False),
    Column("provider", String(30), nullable=False),
    Column("external_id", String(100)),
    Column("repository_owner", String(100), nullable=False),
    Column("name", String(100), nullable=False),
    Column("url", String(300), nullable=False),
    Column("default_branch", String(200), nullable=False),
    Column("status", String(20), nullable=False),
    Column("mode", String(20), nullable=False),
    Column("policy", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("last_ingested_at", DateTime(timezone=True)),
    Column("github_metadata", JSONB),
    Column("source_analysis", JSONB),
    UniqueConstraint("id", "owner_id", name="uq_live_repository_owner"),
    UniqueConstraint(
        "owner_id", "provider", "external_id", name="uq_live_external_repository"
    ),
    UniqueConstraint("owner_id", "url", name="uq_live_owner_url"),
    CheckConstraint(
        "status IN ('active', 'archived')", name="ck_live_repository_status"
    ),
    CheckConstraint(
        "mode IN ('full', 'shadow', 'selective')", name="ck_live_repository_mode"
    ),
    Index("ix_live_repositories_owner", "owner_id", "created_at"),
)

credentials = Table(
    "live_credentials",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("owner_id", Uuid, ForeignKey("live_owners.id"), nullable=False),
    Column("repository_id", Uuid),
    Column("name", String(100), nullable=False),
    Column("token_hash", String(64), nullable=False),
    Column("scopes", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("revoked_at", DateTime(timezone=True)),
    Column("last_used_at", DateTime(timezone=True)),
    ForeignKeyConstraint(
        ["repository_id", "owner_id"],
        ["live_repositories.id", "live_repositories.owner_id"],
        name="fk_live_credential_repository_owner",
    ),
    CheckConstraint("expires_at > created_at", name="ck_live_credential_expiry"),
    Index("ix_live_credentials_repository", "repository_id", "created_at"),
)

runs = Table(
    "live_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("repository_id", Uuid, ForeignKey("live_repositories.id"), nullable=False),
    Column("external_id", String(200), nullable=False),
    Column("workflow_attempt", Integer, nullable=False),
    Column("job", String(200), nullable=False),
    Column("commit_sha", String(64), nullable=False),
    Column("branch", String(200), nullable=False),
    Column("pull_request", Integer),
    Column("started_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=False),
    Column("received_at", DateTime(timezone=True), nullable=False),
    Column("status", String(30), nullable=False),
    Column("mode", String(20), nullable=False),
    Column("exit_code", Integer),
    Column("expected_tests", Integer),
    Column("complete", Boolean, nullable=False),
    Column("optimization_id", Uuid),
    Column("source_type", String(40), nullable=False, server_default="live_ci_report"),
    Column("source_metadata", JSONB),
    UniqueConstraint(
        "repository_id",
        "external_id",
        "workflow_attempt",
        "job",
        name="uq_live_run_identity",
    ),
    UniqueConstraint("id", "repository_id", name="uq_live_run_repository"),
    CheckConstraint("workflow_attempt > 0", name="ck_live_run_attempt"),
    CheckConstraint("expected_tests >= 0", name="ck_live_expected_tests"),
    CheckConstraint("completed_at >= started_at", name="ck_live_run_times"),
    CheckConstraint(
        "mode IN ('full', 'shadow', 'selective', 'unknown')", name="ck_live_run_mode"
    ),
    Index("ix_live_runs_history", "repository_id", "completed_at", "received_at"),
)

test_cases = Table(
    "live_test_cases",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("repository_id", Uuid, ForeignKey("live_repositories.id"), nullable=False),
    Column("framework", String(30), nullable=False),
    Column("canonical_id", String(1024), nullable=False),
    Column("file_path", String(1024)),
    Column("class_name", String(512)),
    Column("name", String(512), nullable=False),
    Column("parameter_id", String(512)),
    Column("first_observed_at", DateTime(timezone=True), nullable=False),
    Column("last_observed_at", DateTime(timezone=True), nullable=False),
    Column("active", Boolean, nullable=False),
    Column("critical", Boolean, nullable=False),
    UniqueConstraint("repository_id", "canonical_id", name="uq_live_test_identity"),
    UniqueConstraint("id", "repository_id", name="uq_live_test_repository"),
)

receipts = Table(
    "live_receipts",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("repository_id", Uuid, ForeignKey("live_repositories.id"), nullable=False),
    Column("run_id", Uuid, nullable=False),
    Column("report_key", String(200), nullable=False),
    Column("checksum", String(64), nullable=False),
    Column("metadata_checksum", String(64), nullable=False),
    Column("record_count", Integer, nullable=False),
    Column("status", String(20), nullable=False),
    Column("received_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["run_id", "repository_id"],
        ["live_runs.id", "live_runs.repository_id"],
        name="fk_live_receipt_run",
    ),
    UniqueConstraint("run_id", "report_key", name="uq_live_report_identity"),
    UniqueConstraint("run_id", "checksum", name="uq_live_report_checksum"),
    UniqueConstraint("id", "repository_id", name="uq_live_receipt_repository"),
)

executions = Table(
    "live_executions",
    metadata,
    Column("id", BigInteger, Identity(), primary_key=True),
    Column("repository_id", Uuid, ForeignKey("live_repositories.id"), nullable=False),
    Column("run_id", Uuid, nullable=False),
    Column("test_case_id", Uuid, nullable=False),
    Column("receipt_id", Uuid, nullable=False),
    Column("attempt", Integer, nullable=False),
    Column("status", String(20), nullable=False),
    Column("duration_seconds", Double),
    Column("observed_at", DateTime(timezone=True), nullable=False),
    Column("available_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["run_id", "repository_id"],
        ["live_runs.id", "live_runs.repository_id"],
        name="fk_live_execution_run",
    ),
    ForeignKeyConstraint(
        ["test_case_id", "repository_id"],
        ["live_test_cases.id", "live_test_cases.repository_id"],
        name="fk_live_execution_test",
    ),
    ForeignKeyConstraint(
        ["receipt_id", "repository_id"],
        ["live_receipts.id", "live_receipts.repository_id"],
        name="fk_live_execution_receipt",
    ),
    UniqueConstraint(
        "run_id", "test_case_id", "attempt", name="uq_live_execution_attempt"
    ),
    CheckConstraint("attempt > 0", name="ck_live_execution_attempt"),
    CheckConstraint(
        "status IN ('passed', 'failed', 'error', 'skipped', 'unknown')",
        name="ck_live_execution_status",
    ),
    CheckConstraint(
        "duration_seconds >= 0 AND duration_seconds < 'Infinity'::double precision",
        name="ck_live_execution_duration",
    ),
    Index(
        "ix_live_execution_history",
        "repository_id",
        "test_case_id",
        "observed_at",
        "available_at",
    ),
)

runs.append_constraint(
    ForeignKeyConstraint(
        ["optimization_id", "repository_id"],
        ["live_optimizations.id", "live_optimizations.repository_id"],
        name="fk_live_run_optimization",
    )
)
github_identities = Table(
    "live_github_identities",
    metadata,
    Column("github_user_id", BigInteger, primary_key=True, autoincrement=False),
    Column(
        "owner_id",
        Uuid,
        ForeignKey("live_owners.id"),
        nullable=False,
        unique=True,
    ),
    Column("github_login", String(100), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)
