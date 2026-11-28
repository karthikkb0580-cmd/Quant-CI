from pathlib import Path

from fastapi import APIRouter, Header, HTTPException, Request

from backend.app.intelligence.static_analysis import (
    analyze_repository_static,
)

router = APIRouter(
    prefix="/static-analysis",
    tags=["Static Analysis"],
)


@router.get("/uploads/{upload_id}")
def analyze_uploaded_project(
    upload_id: str,
    request: Request,
    x_upload_token: str | None = Header(default=None),
):
    if not x_upload_token:
        raise HTTPException(
            status_code=401,
            detail="Upload token required",
        )

    store = request.app.state.upload_store

    try:
        metadata = store.get(upload_id, x_upload_token)
    except (ValueError, KeyError):
        raise HTTPException(
            status_code=404,
            detail="Upload not found",
        )

    project_root = store.root / upload_id / "project"

    if not project_root.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Project directory not found",
        )

    try:
        analysis = analyze_repository_static(project_root)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    return {
        "upload_id": upload_id,
        "analysis": analysis,
    }
