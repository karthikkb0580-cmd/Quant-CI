from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from backend.app.intelligence.dependency_graph import (
    build_dependency_graph,
)
from backend.app.intelligence.evaluation import evaluate_selection

router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"],
)


class EvaluationRequest(BaseModel):
    all_tests: list[str] = Field(min_length=1, max_length=10000)
    selected_tests: list[str] = Field(max_length=10000)
    outcomes: dict[str, str]


@router.get("/dependency-graph/uploads/{upload_id}")
def dependency_graph(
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

    root = store.root / upload_id / "project"

    if not root.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Project directory not found",
        )

    try:
        result = build_dependency_graph(root)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    return {
        "upload_id": upload_id,
        "graph": result,
    }


@router.post("/test-selection")
def test_selection_evaluation(payload: EvaluationRequest):
    try:
        return evaluate_selection(
            payload.all_tests,
            payload.selected_tests,
            payload.outcomes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )
