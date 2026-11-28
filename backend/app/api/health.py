from fastapi import APIRouter, Request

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
    )


@router.get("/readiness", response_model=ReadinessResponse)
def readiness(request: Request):
    settings = request.app.state.settings

    return ReadinessResponse(
        status="ready",
        upload_limit_bytes=settings.max_upload_bytes,
        max_concurrent_jobs=settings.max_concurrent_jobs,
    )
