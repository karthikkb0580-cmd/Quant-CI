from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from backend.app.intelligence.test_impact import analyze_test_impact

router = APIRouter(
    prefix="/test-impact",
    tags=["Test Impact"],
)


class ImpactRequest(BaseModel):
    changed_files: list[str] = Field(min_length=1, max_length=1000)


@router.post("/uploads/{upload_id}")
def analyze_uploaded_test_impact(
    upload_id: str,
    payload: ImpactRequest,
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
        store.get(upload_id, x_upload_token)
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
        analysis = analyze_test_impact(
            project_root,
            payload.changed_files,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    return {
        "upload_id": upload_id,
        "analysis": analysis,
    }
