from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from backend.app.continuous.junit import relative_path
from backend.app.intelligence.documentation import approved_path
from backend.app.intelligence.github import validate_github_url

Name = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")]


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )


class Policy(Input):
    approved_documentation_paths: list[str] = Field(
        default_factory=list, max_length=100
    )

    @field_validator("approved_documentation_paths", mode="before")
    @classmethod
    def validate_documentation_paths(cls, paths):
        if (
            not isinstance(paths, list)
            or len(paths) > 100
            or not all(isinstance(path, str) for path in paths)
        ):
            raise ValueError("Expected up to 100 exact Markdown paths")
        return sorted({approved_path(path) for path in paths})

    alpha: float = Field(default=1, gt=0, le=100)
    beta: float = Field(default=1, gt=0, le=100)
    minimum_full_runs: int = Field(default=5, ge=2, le=1000)
    minimum_observations: int = Field(default=20, ge=1, le=1000000)
    minimum_shadow_runs: int = Field(default=5, ge=1, le=100)
    minimum_failure_observations: int = Field(default=20, ge=1, le=10000)
    minimum_shadow_recall: float = Field(default=0.95, ge=0, le=1)
    stale_days: int = Field(default=14, ge=1, le=365)
    full_suite_every: int = Field(default=10, ge=1, le=100)
    full_suite_max_days: int = Field(default=7, ge=1, le=30)
    minimum_test_observations: int = Field(default=3, ge=1, le=1000)
    mandatory_test_ids: list[Annotated[str, Field(min_length=1, max_length=1024)]] = (
        Field(default_factory=list, max_length=10000)
    )
    mandatory_markers: list[Name] = Field(default_factory=list, max_length=100)
    mandatory_categories: list[Name] = Field(default_factory=list, max_length=100)
    require_new_tests: bool = True
    require_changed_tests: bool = True
    explore_underobserved: bool = True


class RepositoryCreate(Input):
    provider: Literal["github"] = "github"
    external_id: Annotated[str, Field(pattern=r"^[0-9]{1,30}$")] | None = None
    url: str = Field(max_length=300)
    default_branch: str = Field(
        default="main", min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_./-]+$"
    )

    @field_validator("url")
    @classmethod
    def normalize_url(cls, value: str) -> str:
        return validate_github_url(value).removesuffix(".git").lower()


class RepositoryUpdate(Input):
    default_branch: str | None = Field(
        default=None, min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_./-]+$"
    )
    status: Literal["active", "archived"] | None = None
    mode: Literal["full", "shadow", "selective"] | None = None
    policy: Policy | None = None


class RepositoryView(BaseModel):
    id: UUID
    owner_id: UUID
    provider: str
    external_id: str | None
    repository_owner: str
    name: str
    url: str
    default_branch: str
    status: str
    mode: str
    policy: Policy
    created_at: datetime
    updated_at: datetime
    last_ingested_at: datetime | None
    github_metadata: dict | None = None


class RepositoryPage(BaseModel):
    items: list[RepositoryView]
    offset: int
    limit: int


class CredentialCreate(Input):
    name: str = Field(min_length=1, max_length=100)
    scopes: list[Literal["read", "reports", "optimize"]] = Field(
        default_factory=lambda: ["read", "reports", "optimize"],
        min_length=1,
        max_length=3,
    )
    expires_days: int = Field(default=90, ge=1, le=365)


class CredentialView(BaseModel):
    id: UUID
    name: str
    repository_id: UUID | None
    scopes: list[str]
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    last_used_at: datetime | None


class CredentialIssued(CredentialView):
    token: str


class RunMetadata(Input):
    external_id: str = Field(min_length=1, max_length=200)
    workflow_attempt: int = Field(default=1, ge=1, le=100000)
    job: str = Field(min_length=1, max_length=200)
    commit_sha: str = Field(pattern=r"^[0-9a-fA-F]{7,64}$")
    branch: str = Field(min_length=1, max_length=200)
    pull_request: int | None = Field(default=None, ge=1)
    started_at: AwareDatetime
    completed_at: AwareDatetime
    mode: Literal["full", "shadow", "selective", "unknown"] = "full"
    exit_code: int | None = Field(ge=0, le=255)
    expected_tests: int | None = Field(default=None, ge=0, le=100000)
    optimization_id: UUID | None = None

    @model_validator(mode="after")
    def ordered_times(self) -> RunMetadata:
        if self.completed_at < self.started_at:
            raise ValueError("Run completion cannot precede its start")
        return self


class ReportInput(Input):
    report_id: str = Field(min_length=1, max_length=200)
    test_attempt: int = Field(default=1, ge=1, le=1000)
    run: RunMetadata
    xml: str = Field(min_length=1, max_length=5000000)


class IngestionView(BaseModel):
    receipt_id: UUID
    run_id: UUID
    status: Literal["processed", "duplicate"]
    inserted_executions: int
    report_executions: int
    run_complete: bool


class TestStatistics(BaseModel):
    canonical_id: str
    critical: bool
    file_path: str | None
    framework: str
    identity_provenance: str
    identity_confidence: str
    total_executions: int
    eligible_executions: int
    passed: int
    failed: int
    error: int
    skipped: int
    unknown: int
    recent_failures: int
    average_duration: float | None
    median_duration: float | None
    duration_observations: int
    estimated_duration: float | None
    last_execution_at: datetime
    last_failure_at: datetime | None
    failure_probability: float
    posterior_standard_deviation: float
    limited_history: bool
    estimator: str
    as_of: datetime


class TestPage(BaseModel):
    items: list[TestStatistics]
    offset: int
    limit: int
    as_of: datetime


class HistorySummary(BaseModel):
    executions: int
    observed_tests: int
    eligible_executions: int
    failures: int
    tests_with_durations: int
    last_execution_at: datetime | None
    full_runs: int
    last_full_run_at: datetime | None
    duration_coverage: float | None
    as_of: datetime


class DailyOutcomes(BaseModel):
    day: date
    observations: int
    failed: int
    errors: int


class SourceObservations(BaseModel):
    source_type: str
    observations: int


class DataQuality(BaseModel):
    observations: int
    duration_observations: int
    average_observed_duration: float | None
    passed: int
    failed: int
    error: int
    skipped: int
    unknown: int
    historical_failure_rate: float | None
    duration_coverage: float | None
    daily_outcomes: list[DailyOutcomes]
    sources: list[SourceObservations]
    as_of: datetime
    window_days: int
    completeness_note: str


class ReadinessView(BaseModel):
    state: str
    selective_ready: bool
    reasons: list[str]
    history: HistorySummary
    policy: Policy
    thresholds_are_operator_policy: bool


class RunView(RunMetadata):
    id: UUID
    repository_id: UUID
    received_at: datetime
    status: str
    complete: bool
    source_type: str = "live_ci_report"
    source_metadata: dict | None = None


class RunPage(BaseModel):
    items: list[RunView]
    offset: int
    limit: int


class Candidate(Input):
    canonical_id: str = Field(min_length=1, max_length=1024)
    markers: list[Name] = Field(default_factory=list, max_length=50)
    categories: list[Name] = Field(default_factory=list, max_length=50)
    file_path: str | None = Field(default=None, max_length=1024)
    changed: bool = False

    @field_validator("file_path")
    @classmethod
    def repository_path(cls, value: str | None) -> str | None:
        return relative_path(value) if value is not None else None


class SelectionInput(Input):
    commit_sha: str = Field(pattern=r"^[0-9a-fA-F]{7,64}$")
    budget_seconds: float = Field(ge=0, le=31536000)
    candidates: list[Candidate] = Field(min_length=1, max_length=10000)
    discovery_complete: bool = False
    changed_files: list[Annotated[str, Field(min_length=1, max_length=1024)]] = Field(
        default_factory=list, max_length=10000
    )

    @model_validator(mode="after")
    def unique_candidates(self) -> SelectionInput:
        self.changed_files = [relative_path(path) for path in self.changed_files]
        identifiers = [candidate.canonical_id for candidate in self.candidates]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("Candidate identifiers must be unique")
        return self


class CandidateEstimate(BaseModel):
    canonical_id: str
    failure_probability: float
    estimated_duration: float | None
    eligible_executions: int
    limited_history: bool
    mandatory: bool
    reason: str
    selected: bool
    rank: int | None


class SelectionView(BaseModel):
    id: UUID
    repository_id: UUID
    commit_sha: str
    selected_at: datetime
    algorithm: str
    estimator: str
    solver_seconds: float
    status: str
    operating_mode: str
    execution_mode: Literal["full", "selective"]
    selected_tests: list[str]
    mandatory_tests: list[str]
    execution_tests: list[str]
    candidate_count: int
    selected_count: int
    budget_seconds: float
    estimated_duration: float | None
    candidate_duration: float | None
    budget_utilization: float | None
    expected_failed_tests: float
    feasible: bool
    warnings: list[str]
    readiness: ReadinessView
    candidates: list[CandidateEstimate]


class OptimizationPage(BaseModel):
    items: list[SelectionView]
    offset: int
    limit: int


class CriticalTests(Input):
    identifiers: list[Annotated[str, Field(min_length=1, max_length=1024)]] = Field(
        min_length=1, max_length=10000
    )
    critical: bool


class ShadowEvaluation(BaseModel):
    run_id: UUID
    optimization_id: UUID
    completed_at: datetime
    evaluable: bool
    observed_tests: int
    candidate_count: int
    selected_count: int
    observed_failures: int | None
    caught_failures: int | None
    missed_failures: int | None
    failure_recall: float | None
    failure_precision: float | None
    selection_rate: float
    estimated_runtime_reduction: float | None
    budget_compliant: bool
    limitation: str | None


class AnalyticsView(BaseModel):
    items: list[ShadowEvaluation]
    evaluated_runs: int
    linked_runs: int
    observed_failures: int | None
    caught_failures: int | None
    missed_failures: int | None
    failure_recall: float | None
    window_limit: int
    as_of: datetime
    actual_ci_runtime_savings: float | None
