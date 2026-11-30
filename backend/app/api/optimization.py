from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.history.test_optimizer import (
    TestCandidate,
    optimize_tests,
)


router = APIRouter(prefix="/api/optimization", tags=["Optimization"])


class CandidateInput(BaseModel):
    test_id: str = Field(min_length=1)
    risk_score: float = Field(ge=0, le=1)
    estimated_duration: float = Field(gt=0)


class OptimizationRequest(BaseModel):
    candidates: list[CandidateInput] = Field(min_length=1)
    budget_seconds: float = Field(ge=0)


@router.post("/select")
def select_tests(request: OptimizationRequest):
    candidates = [
        TestCandidate(
            test_id=item.test_id,
            risk_score=item.risk_score,
            estimated_duration=item.estimated_duration,
        )
        for item in request.candidates
    ]

    identifiers = [item.test_id for item in candidates]

    if len(identifiers) != len(set(identifiers)):
        raise HTTPException(
            status_code=422,
            detail="Duplicate test IDs are not allowed",
        )

    result = optimize_tests(candidates, request.budget_seconds)

    return {
        **result,
        "selection_method": "greedy_risk_per_estimated_second",
        "risk_score_source": "request_supplied",
        "duration_source": "request_supplied",
    }
