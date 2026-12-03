from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError

from backend.app.continuous.auth import live_engine
from backend.app.deployment import CAPABILITIES, build_revision, database_is_ready
from backend.app.schemas.health import (
    HealthResponse,
    ReadinessResponse,
)

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request):
    settings = request.app.state.settings

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        revision=build_revision(),
        capabilities=list(CAPABILITIES),
    )


@router.get("/readiness", response_model=ReadinessResponse)
def readiness(request: Request):
    settings = request.app.state.settings
    checked = settings.environment == "production"
    if checked:
        try:
            ready = database_is_ready(live_engine(request))
        except SQLAlchemyError, ValueError:
            ready = False
        if not ready:
            raise HTTPException(
                503, "Database is unavailable or migrations are incomplete"
            )

    return ReadinessResponse(
        status="ready",
        upload_limit_bytes=settings.max_upload_bytes,
        max_concurrent_jobs=settings.max_concurrent_jobs,
        database="ready" if checked else "not_checked",
        revision=build_revision(),
    )
