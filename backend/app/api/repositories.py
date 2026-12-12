from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import AwareDatetime, Field, SecretStr
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from backend.app.continuous.analytics import shadow_analytics
from backend.app.continuous.auth import (
    Principal,
    authenticate,
    issue_credential,
    live_engine,
    repository_access,
    utcnow,
)
from backend.app.continuous.github_sessions import github_access_token
from backend.app.continuous.ingestion import ingest
from backend.app.continuous.schemas import (
    AnalyticsView,
    CredentialCreate,
    CredentialIssued,
    CredentialView,
    CriticalTests,
    HistorySummary,
    IngestionView,
    OptimizationPage,
    Policy,
    ReadinessView,
    ReportInput,
    RepositoryCreate,
    RepositoryPage,
    RepositoryUpdate,
    RepositoryView,
    RunPage,
    SelectionInput,
    SelectionView,
    TestPage,
)
from backend.app.continuous.selection import recommend
from backend.app.continuous.statistics import (
    history_summary,
    readiness,
    test_statistics,
)
from backend.app.continuous.tables import (
    credentials,
    optimizations,
    repositories,
    runs,
    test_cases,
)
from backend.app.intelligence.github import (
    clone_public_repository,
)
from backend.app.intelligence.project_review import review_project
from backend.app.intelligence.source_executor import (
    SourceAnalysisFailure,
    SourceAnalysisTimeout,
    execute_source_analysis,
)

router = APIRouter(prefix="/repositories", tags=["Repositories"])
User = Annotated[Principal, Depends(authenticate)]


class ConnectRepository(RepositoryCreate):
    github_token: SecretStr | None = Field(default=None, max_length=500)


@router.post("/connect", response_model=RepositoryView, status_code=201)
def connect_repository(payload: ConnectRepository, request: Request, user: User):
    from integrations.python_collector.collector import discover
    from integrations.python_collector.github_client import (
        CollectionError,
        GitHubClient,
    )

    user.require_owner()
    slug = "/".join(payload.url.rsplit("/", 2)[-2:])
    try:
        metadata = discover(
            GitHubClient(github_access_token(user, payload.github_token)),
            slug,
        )
    except CollectionError as error:
        raise HTTPException(422, {"code": error.code, "message": str(error)}) from None
    repository = create_repository(
        RepositoryCreate(
            url=payload.url,
            external_id=metadata["id"],
            default_branch=metadata["default_branch"],
        ),
        request,
        user,
    )
    with live_engine(request).begin() as connection:
        connection.execute(
            update(repositories)
            .where(repositories.c.id == repository["id"])
            .values(github_metadata=metadata)
        )
    return {**repository, "github_metadata": metadata}


def build_source_analysis(url):
    with TemporaryDirectory(prefix="quantci-source-") as folder:
        destination = Path(folder) / "project"

        snapshot = clone_public_repository(url, destination)
        report = review_project(destination)
        discovery = report["test_discovery"]

        candidates = list(
            dict.fromkeys(
                item["id"]
                for item in discovery["python_test_cases"]
                if 0 < len(item["id"]) <= 1024
            )
        )

        return {
            "commit_sha": snapshot["commit_sha"],
            "analyzed_at": utcnow().isoformat(),
            "analysis_type": "static_source_analysis",
            "execution_performed": False,
            "summary": report["summary"],
            "safety": report["safety"],
            "test_file_count": discovery["test_file_count"],
            "python_test_case_count": discovery["python_test_case_count"],
            "ci_configuration_count": discovery["ci_configuration_count"],
            "candidate_count": len(candidates),
            "candidates": candidates,
            "candidates_truncated": False,
            "findings": report["findings"][:100],
            "finding_count": len(report["findings"]),
            "test_plan": report["test_plan"][:100],
            "test_plan_count": len(report["test_plan"]),
            "limitations": report["limitations"],
        }


@router.get("/{repository_id}/source-analysis")
def get_source_analysis(
    repository_id: UUID,
    request: Request,
    user: User,
):
    with live_engine(request).connect() as connection:
        repository = repository_access(connection, user, repository_id)

        return repository["source_analysis"]


@router.post("/{repository_id}/source-analysis")
async def analyze_repository_source(
    repository_id: UUID,
    request: Request,
    user: User,
):
    user.require_owner()

    engine = live_engine(request)

    with engine.connect() as connection:
        repository = repository_access(connection, user, repository_id)

    if repository["status"] != "active":
        raise HTTPException(409, "Repository is archived")

    metadata = repository.get("github_metadata") or {}

    if metadata.get("visibility") != "public":
        raise HTTPException(
            403,
            "Source analysis requires a verified public repository",
        )

    lock = request.app.state.upload_lock

    if lock.locked():
        raise HTTPException(
            status_code=429,
            detail="The analysis worker is busy. Please retry in 30 seconds.",
            headers={"Retry-After": "30"},
        )

    async with lock:
        try:
            report = await execute_source_analysis(
                repository["url"],
                timeout=210,
            )
        except SourceAnalysisTimeout as failure:
            raise HTTPException(504, str(failure)) from failure
        except SourceAnalysisFailure as failure:
            raise HTTPException(422, str(failure)) from failure

        with engine.begin() as connection:
            current = repository_access(
                connection,
                user,
                repository_id,
                lock=True,
            )

            if (
                current["status"] != "active"
                or current["url"] != repository["url"]
                or (current.get("github_metadata") or {}).get("visibility") != "public"
            ):
                raise HTTPException(
                    409,
                    "Repository configuration changed during analysis",
                )

            connection.execute(
                update(repositories)
                .where(
                    repositories.c.id == repository_id,
                    repositories.c.owner_id == user.owner_id,
                )
                .values(source_analysis=report)
            )

        return report


@router.get("/{repository_id}/source-analysis/candidates")
def get_source_candidates(
    repository_id: UUID,
    request: Request,
    user: User,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: str = Query("", max_length=200),
    commit_sha: str | None = Query(None, max_length=64),
) -> dict:
    from backend.app.intelligence.candidate_pagination import paginate_candidates

    user.require_owner()

    with live_engine(request).connect() as connection:
        repository = repository_access(connection, user, repository_id)
        report = repository.get("source_analysis")

    if not report:
        raise HTTPException(404, "Run source analysis first")

    if commit_sha and report.get("commit_sha") != commit_sha:
        raise HTTPException(409, "Source analysis commit changed")

    return paginate_candidates(report, offset, limit, search)


@router.get("/{repository_id}/workflow")
def get_workflow(repository_id: UUID, request: Request, user: User) -> Response:
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id)
    template = (
        Path(__file__).resolve().parents[3] / "integrations/github-actions/quantci.yml"
    )
    return Response(
        template.read_text(encoding="utf-8"),
        media_type="text/yaml",
        headers={
            "Content-Disposition": 'attachment; filename="quantci.yml"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/{repository_id}/analytics", response_model=AnalyticsView)
def get_analytics(repository_id: UUID, request: Request, user: User) -> dict:
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id)
        return shadow_analytics(connection, repository_id, utcnow())


@router.post("/{repository_id}/optimize", response_model=SelectionView)
def optimize_repository(
    repository_id: UUID, payload: SelectionInput, request: Request, user: User
) -> dict:
    return recommend(live_engine(request), user, repository_id, payload)


@router.get("/{repository_id}/optimizations", response_model=OptimizationPage)
def get_optimizations(
    repository_id: UUID,
    request: Request,
    user: User,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> dict:
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id)
        items = list(
            connection.scalars(
                select(optimizations.c.response)
                .where(optimizations.c.repository_id == repository_id)
                .order_by(optimizations.c.selected_at.desc(), optimizations.c.id)
                .offset(offset)
                .limit(limit)
            )
        )
    return {"items": items, "offset": offset, "limit": limit}


@router.patch("/{repository_id}/tests/critical", status_code=204)
def mark_critical(
    repository_id: UUID, payload: CriticalTests, request: Request, user: User
) -> Response:
    user.require_owner()
    with live_engine(request).begin() as connection:
        repository_access(connection, user, repository_id, lock=True)
        found = set(
            connection.scalars(
                select(test_cases.c.canonical_id).where(
                    test_cases.c.repository_id == repository_id,
                    test_cases.c.canonical_id.in_(payload.identifiers),
                )
            )
        )
        if found != set(payload.identifiers):
            raise HTTPException(
                422, "Every critical test must belong to this repository"
            )
        connection.execute(
            update(test_cases)
            .where(
                test_cases.c.repository_id == repository_id,
                test_cases.c.canonical_id.in_(payload.identifiers),
            )
            .values(critical=payload.critical)
        )
    return Response(status_code=204)


def history_cutoff(as_of: datetime | None) -> datetime:
    now = utcnow()
    if as_of is not None and as_of > now:
        raise HTTPException(422, "History cutoff cannot be in the future")
    return as_of or now


@router.get("/{repository_id}/tests", response_model=TestPage)
def get_tests(
    repository_id: UUID,
    request: Request,
    user: User,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    as_of: AwareDatetime | None = None,
) -> dict:
    before = history_cutoff(as_of)
    with live_engine(request).connect() as connection:
        repository = repository_access(connection, user, repository_id)
        items = test_statistics(
            connection, repository, before, offset=offset, limit=limit
        )
    return {"items": items, "offset": offset, "limit": limit, "as_of": before}


@router.get("/{repository_id}/statistics", response_model=HistorySummary)
def get_statistics(
    repository_id: UUID,
    request: Request,
    user: User,
    as_of: AwareDatetime | None = None,
) -> dict:
    with live_engine(request).connect() as connection:
        repository = repository_access(connection, user, repository_id)
        return history_summary(connection, repository, history_cutoff(as_of))


@router.get("/{repository_id}/readiness", response_model=ReadinessView)
def get_readiness(repository_id: UUID, request: Request, user: User) -> dict:
    with live_engine(request).connect() as connection:
        repository = repository_access(connection, user, repository_id)
        return readiness(connection, repository, utcnow())


@router.get("/{repository_id}/runs", response_model=RunPage)
def get_runs(
    repository_id: UUID,
    request: Request,
    user: User,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    mode: str | None = None,
) -> dict:
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id)
        query = select(runs).where(runs.c.repository_id == repository_id)
        if mode:
            query = query.where(runs.c.mode == mode)
        items = list(
            connection.execute(
                query.order_by(runs.c.completed_at.desc(), runs.c.id)
                .offset(offset)
                .limit(limit)
            ).mappings()
        )
    return {"items": items, "offset": offset, "limit": limit}


@router.post("/{repository_id}/reports", response_model=IngestionView)
def submit_report(
    repository_id: UUID, payload: ReportInput, request: Request, user: User
) -> dict:
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id, "reports")
    return ingest(live_engine(request), user, repository_id, payload)


@router.post("", response_model=RepositoryView, status_code=201)
def create_repository(payload: RepositoryCreate, request: Request, user: User) -> dict:
    user.require_owner()
    now = utcnow()
    repository_owner, name = payload.url.rsplit("/", 2)[-2:]
    record = {
        **payload.model_dump(),
        "id": uuid4(),
        "owner_id": user.owner_id,
        "repository_owner": repository_owner,
        "name": name,
        "status": "active",
        "mode": "shadow",
        "policy": Policy().model_dump(),
        "created_at": now,
        "updated_at": now,
        "last_ingested_at": None,
    }
    try:
        with live_engine(request).begin() as connection:
            connection.execute(repositories.insert().values(**record))
    except IntegrityError:
        raise HTTPException(
            409, "This repository is already registered for this owner"
        ) from None
    return record


@router.get("", response_model=RepositoryPage)
def list_repositories(
    request: Request,
    user: User,
    offset: int = Query(0, ge=0, le=1000000),
    limit: int = Query(50, ge=1, le=100),
) -> dict:
    user.require_owner()
    with live_engine(request).connect() as connection:
        records = (
            connection.execute(
                select(repositories)
                .where(repositories.c.owner_id == user.owner_id)
                .order_by(repositories.c.created_at.desc(), repositories.c.id)
                .offset(offset)
                .limit(limit)
            )
            .mappings()
            .all()
        )
    return {"items": records, "offset": offset, "limit": limit}


@router.get("/{repository_id}", response_model=RepositoryView)
def get_repository(repository_id: UUID, request: Request, user: User) -> dict:
    with live_engine(request).connect() as connection:
        return repository_access(connection, user, repository_id)


@router.patch("/{repository_id}", response_model=RepositoryView)
def patch_repository(
    repository_id: UUID, payload: RepositoryUpdate, request: Request, user: User
) -> dict:
    user.require_owner()
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    with live_engine(request).begin() as connection:
        repository = repository_access(connection, user, repository_id, lock=True)
        if "policy" in changes:
            changes["policy"] = Policy.model_validate(
                {**repository["policy"], **changes["policy"]}
            ).model_dump()
        if (
            changes.get("mode") == "selective"
            and not readiness(connection, {**repository, **changes}, utcnow())[
                "selective_ready"
            ]
        ):
            raise HTTPException(
                409,
                "Complete the shadow readiness requirements before enabling selective execution",
            )
        if changes:
            changes["updated_at"] = utcnow()
            connection.execute(
                update(repositories)
                .where(repositories.c.id == repository_id)
                .values(**changes)
            )
        if changes.get("status") == "archived":
            connection.execute(
                update(credentials)
                .where(
                    credentials.c.repository_id == repository_id,
                    credentials.c.revoked_at.is_(None),
                )
                .values(revoked_at=utcnow())
            )
        return repository_access(connection, user, repository_id)


@router.post(
    "/{repository_id}/integrations", response_model=CredentialIssued, status_code=201
)
def create_integration(
    repository_id: UUID, payload: CredentialCreate, request: Request, user: User
) -> dict:
    user.require_owner()
    with live_engine(request).begin() as connection:
        repository = repository_access(connection, user, repository_id, lock=True)
        if repository["status"] != "active":
            raise HTTPException(
                409, "Restore the repository before creating a credential"
            )
        record, token = issue_credential(
            connection,
            user.owner_id,
            payload.name,
            sorted(set(payload.scopes)),
            payload.expires_days,
            repository_id,
        )
    return {**record, "token": token}


@router.get("/{repository_id}/integrations", response_model=list[CredentialView])
def list_integrations(
    repository_id: UUID,
    request: Request,
    user: User,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
) -> list:
    user.require_owner()
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id)
        return list(
            connection.execute(
                select(credentials)
                .where(credentials.c.repository_id == repository_id)
                .order_by(credentials.c.created_at.desc(), credentials.c.id)
                .offset(offset)
                .limit(limit)
            ).mappings()
        )


@router.delete("/{repository_id}/integrations/{credential_id}", status_code=204)
def revoke_integration(
    repository_id: UUID, credential_id: UUID, request: Request, user: User
) -> Response:
    user.require_owner()
    with live_engine(request).begin() as connection:
        repository_access(connection, user, repository_id, lock=True)
        result = connection.execute(
            update(credentials)
            .where(
                credentials.c.id == credential_id,
                credentials.c.repository_id == repository_id,
            )
            .values(revoked_at=utcnow())
        )
        if not result.rowcount:
            raise HTTPException(404, "Credential not found")
    return Response(status_code=204)
