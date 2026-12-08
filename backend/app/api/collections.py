from datetime import datetime, timedelta
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field, SecretStr, computed_field
from sqlalchemy import select, update

from backend.app.continuous.auth import (
    Principal,
    authenticate,
    live_engine,
    repository_access,
    utcnow,
)
from backend.app.continuous.collection_tables import collections
from backend.app.continuous.github_sessions import github_access_token
from backend.app.continuous.quality import data_quality
from backend.app.continuous.schemas import DataQuality, Input
from integrations.python_collector.collector import collect

router = APIRouter(prefix="/repositories", tags=["Historical collection"])
User = Annotated[Principal, Depends(authenticate)]


@router.get("/{repository_id}/data-quality", response_model=DataQuality)
def get_data_quality(repository_id: UUID, request: Request, user: User):
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id)
        return data_quality(connection, repository_id, utcnow())


class CollectionInput(Input):
    github_token: SecretStr | None = Field(default=None, max_length=500)
    history_days: int = Field(default=30, ge=1, le=365)
    max_runs: int = Field(default=100, ge=1, le=500)
    max_artifacts: int = Field(default=100, ge=1, le=500)
    dry_run: bool = False
    artifact_patterns: list[Annotated[str, Field(min_length=1, max_length=100)]] = (
        Field(
            default_factory=lambda: [
                "*junit*",
                "*test-results*",
                "*pytest-results*",
                "*test-report*",
                "*test_results*",
                "*test_report*",
                "*pytest*",
                "*testresults*",
                "*junitxml*",
            ],
            min_length=1,
            max_length=20,
        )
    )


class ResumeInput(Input):
    github_token: SecretStr | None = Field(default=None, max_length=500)


class CollectionView(BaseModel):
    id: UUID
    repository_id: UUID
    status: str
    options: dict
    summary: dict
    cancel_requested: bool
    created_at: datetime
    updated_at: datetime
    error_code: str | None

    @computed_field
    @property
    def interrupted(self) -> bool:
        return self.status in (
            "queued",
            "collecting",
        ) and self.updated_at < utcnow() - timedelta(minutes=15)


class CollectionPage(BaseModel):
    items: list[CollectionView]
    offset: int
    limit: int


def active_job(connection, repository_id):
    return connection.execute(
        select(collections.c.id).where(
            collections.c.repository_id == repository_id,
            collections.c.status.in_(("queued", "collecting")),
            collections.c.updated_at > utcnow() - timedelta(minutes=15),
        )
    ).first()


@router.post(
    "/{repository_id}/collections", response_model=CollectionView, status_code=202
)
def start_collection(
    repository_id: UUID,
    payload: CollectionInput,
    request: Request,
    user: User,
    tasks: BackgroundTasks,
):
    engine = live_engine(request)
    now = utcnow()
    with engine.begin() as connection:
        repository = repository_access(
            connection, user, repository_id, "reports", lock=True
        )
        if repository["status"] != "active":
            raise HTTPException(409, "Repository is archived")

        access_token = github_access_token(user, payload.github_token)

        if active_job(connection, repository_id):
            raise HTTPException(409, "A collection is already in progress")
        job = {
            "id": uuid4(),
            "repository_id": repository_id,
            "status": "queued",
            "options": payload.model_dump(exclude={"github_token"}),
            "checkpoint": {},
            "summary": {},
            "cancel_requested": False,
            "created_at": now,
            "updated_at": now,
            "error_code": None,
        }
        connection.execute(collections.insert().values(**job))
    tasks.add_task(
        collect,
        engine,
        user,
        repository_id,
        job["id"],
        access_token,
    )
    return job


@router.get("/{repository_id}/collections", response_model=CollectionPage)
def list_collections(
    repository_id: UUID,
    request: Request,
    user: User,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id)
        jobs = list(
            connection.execute(
                select(collections)
                .where(collections.c.repository_id == repository_id)
                .order_by(collections.c.created_at.desc(), collections.c.id)
                .offset(offset)
                .limit(limit)
            ).mappings()
        )
    return {"items": jobs, "offset": offset, "limit": limit}


@router.get("/{repository_id}/collection-status", response_model=CollectionView | None)
def collection_status(repository_id: UUID, request: Request, user: User):
    return next(
        iter(list_collections(repository_id, request, user, 0, 1)["items"]), None
    )


def find_job(connection, repository_id, collection_id):
    job = (
        connection.execute(
            select(collections).where(
                collections.c.repository_id == repository_id,
                collections.c.id == collection_id,
            )
        )
        .mappings()
        .first()
    )
    if job is None:
        raise HTTPException(404, "Collection not found")
    return dict(job)


@router.get(
    "/{repository_id}/collections/{collection_id}", response_model=CollectionView
)
def get_collection(
    repository_id: UUID, collection_id: UUID, request: Request, user: User
):
    with live_engine(request).connect() as connection:
        repository_access(connection, user, repository_id)
        return find_job(connection, repository_id, collection_id)


@router.post(
    "/{repository_id}/collections/{collection_id}/cancel", response_model=CollectionView
)
def cancel_collection(
    repository_id: UUID, collection_id: UUID, request: Request, user: User
):
    with live_engine(request).begin() as connection:
        repository_access(connection, user, repository_id, "reports", lock=True)
        job = find_job(connection, repository_id, collection_id)
        if job["status"] in ("queued", "collecting"):
            connection.execute(
                update(collections)
                .where(collections.c.id == collection_id)
                .values(cancel_requested=True, updated_at=utcnow())
            )
        return find_job(connection, repository_id, collection_id)


@router.post(
    "/{repository_id}/collections/{collection_id}/resume",
    response_model=CollectionView,
    status_code=202,
)
def resume_collection(
    repository_id: UUID,
    collection_id: UUID,
    payload: ResumeInput,
    request: Request,
    user: User,
    tasks: BackgroundTasks,
):
    engine = live_engine(request)
    with engine.begin() as connection:
        repository_access(connection, user, repository_id, "reports", lock=True)
        find_job(connection, repository_id, collection_id)

        access_token = github_access_token(user, payload.github_token)

        if active_job(connection, repository_id):
            raise HTTPException(
                409,
                "A collection is already in progress; interrupted jobs can resume after 15 minutes",
            )
        connection.execute(
            update(collections)
            .where(collections.c.id == collection_id)
            .values(
                status="queued",
                error_code=None,
                cancel_requested=False,
                updated_at=utcnow(),
            )
        )
        job = find_job(connection, repository_id, collection_id)
    tasks.add_task(
        collect,
        engine,
        user,
        repository_id,
        collection_id,
        access_token,
    )
    return job
