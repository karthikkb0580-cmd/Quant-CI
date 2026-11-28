from fastapi import APIRouter, Header, HTTPException, Request

from backend.app.intelligence.test_discovery import discover_tests
from backend.app.intelligence.execution_policy import evaluate_execution

router = APIRouter(
    prefix="/test-discovery",
    tags=["Test Discovery"],
)


@router.get("/uploads/{upload_id}")
def discover_uploaded_tests(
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
        analysis = discover_tests(project_root)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    return {
        "upload_id": upload_id,
        "analysis": analysis,
    }


@router.get("/execution-policy")
def execution_policy():
    decision = evaluate_execution(source="github")

    return {
        "execution_enabled": decision.allowed,
        "reason": decision.reason,
        "isolation_required": decision.isolation_required,
    }
