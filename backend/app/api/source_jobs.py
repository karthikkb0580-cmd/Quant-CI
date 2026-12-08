from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select

from backend.app.continuous.auth import (
    Principal,
    authenticate,
    live_engine,
)
from backend.app.continuous.job_auth import validate_job_credential
from backend.app.continuous.job_cancellation import cancel_source_job
from backend.app.continuous.job_submission import (
    get_source_job,
    public_job_view,
    submit_source_job,
)
from backend.app.continuous.job_tables import background_jobs

router = APIRouter(
    prefix="/repositories",
    tags=["Source analysis jobs"],
)

User = Annotated[Principal, Depends(authenticate)]
jobs = background_jobs


@router.post("/{repository_id}/source-jobs", status_code=202)
def create_job(repository_id: UUID, request: Request, user: User):
    with live_engine(request).begin() as connection:
        job, created = submit_source_job(
            connection,
            user,
            repository_id,
        )

        return {
            **public_job_view(job),
            "created": created,
        }


@router.get("/{repository_id}/source-jobs")
def list_jobs(
    repository_id: UUID,
    request: Request,
    user: User,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    user.require_owner()

    with live_engine(request).begin() as connection:
        validate_job_credential(
            connection,
            user.owner_id,
            user.credential_id,
            repository_id,
        )

        records = (
            connection.execute(
                select(jobs)
                .where(
                    jobs.c.owner_id == user.owner_id,
                    jobs.c.repository_id == repository_id,
                    jobs.c.job_type == "source_analysis",
                )
                .order_by(
                    jobs.c.created_at.desc(),
                    jobs.c.id.desc(),
                )
                .offset(offset)
                .limit(limit + 1)
            )
            .mappings()
            .all()
        )

        return {
            "items": [public_job_view(record) for record in records[:limit]],
            "offset": offset,
            "limit": limit,
            "has_more": len(records) > limit,
        }


@router.get("/{repository_id}/source-jobs/{job_id}")
def read_job(
    repository_id: UUID,
    job_id: UUID,
    request: Request,
    user: User,
):
    with live_engine(request).begin() as connection:
        job = get_source_job(
            connection,
            user,
            repository_id,
            job_id,
        )

        if job is None:
            raise HTTPException(404, "Source analysis job not found")

        return public_job_view(job)


@router.post("/{repository_id}/source-jobs/{job_id}/cancel")
def cancel_job(
    repository_id: UUID,
    job_id: UUID,
    request: Request,
    user: User,
):
    with live_engine(request).begin() as connection:
        job = cancel_source_job(
            connection,
            user,
            repository_id,
            job_id,
        )

        if job is None:
            raise HTTPException(404, "Source analysis job not found")

        return public_job_view(job)
