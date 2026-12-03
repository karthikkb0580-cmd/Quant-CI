import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import bindparam, text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database import database_url, history_connection
from backend.app.history.failure_baseline import HistoricalFailureBaseline
from backend.app.history.optimizer import (
    TestCandidate,
    optimize_tests,
)

router = APIRouter(prefix="/api/optimization", tags=["Optimization"])


def research_only(request: Request):
    if request.app.state.settings.environment == "production":
        raise HTTPException(404, "Research endpoints are unavailable in production")


class CandidateInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)

    test_id: str = Field(min_length=1, max_length=1024)
    risk_score: float = Field(ge=0, le=1)
    estimated_duration: float = Field(gt=0)


class OptimizationRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    candidates: list[CandidateInput] = Field(min_length=1, max_length=10000)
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


class HistoricalCandidateInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)

    test_id: str = Field(min_length=1, max_length=1024)
    estimated_duration: float = Field(gt=0)


class HistoricalOptimizationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)

    repository: str = Field(min_length=1, max_length=256)
    candidates: list[HistoricalCandidateInput] = Field(min_length=1, max_length=10000)
    budget_seconds: float = Field(ge=0)


@router.post("/select-from-history", dependencies=[Depends(research_only)])
def select_tests_from_history(request: HistoricalOptimizationRequest):
    identifiers = [item.test_id for item in request.candidates]

    if len(identifiers) != len(set(identifiers)):
        raise HTTPException(
            status_code=422,
            detail="Duplicate test IDs are not allowed",
        )

    root = Path(__file__).resolve().parents[3]
    database = root / "data/processed/history/quantci_history.sqlite3"
    manifest_path = root / "results/history/chronological_split_v2.json"

    if (not database_url() and not database.is_file()) or not manifest_path.is_file():
        raise HTTPException(
            status_code=503,
            detail="Historical training data is unavailable",
        )

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        partition = manifest["repositories"][request.repository]["train"]
        commit_shas = partition["commit_shas"]
    except OSError:
        raise HTTPException(
            status_code=503, detail="Historical training data is unavailable"
        ) from None
    except KeyError, TypeError, ValueError:
        raise HTTPException(
            status_code=422,
            detail="Repository has no configured training partition",
        )

    if not commit_shas:
        raise HTTPException(
            status_code=422,
            detail="Training partition is empty",
        )

    baseline = HistoricalFailureBaseline()
    try:
        with history_connection(database) as connection:
            rows = connection.execute(
                text("""
                SELECT test_id, failed
                FROM ci_executions
                WHERE project = :repository
                AND commit_sha IN :commits
                ORDER BY observed_at, run_id, test_id
                """).bindparams(bindparam("commits", expanding=True)),
                {"repository": request.repository, "commits": commit_shas},
            ).fetchall()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Historical database could not be read",
        )

    for test_id, failed in rows:
        baseline.update(request.repository, test_id, failed)

    if any(
        (request.repository, test_id) not in baseline.history for test_id in identifiers
    ):
        raise HTTPException(
            status_code=422,
            detail="Candidates must belong to the selected repository's training history",
        )

    candidates = [
        TestCandidate(
            test_id=item.test_id,
            risk_score=baseline.predict(request.repository, item.test_id),
            estimated_duration=item.estimated_duration,
        )
        for item in request.candidates
    ]

    result = optimize_tests(candidates, request.budget_seconds)

    return {
        **result,
        "repository": request.repository,
        "selection_method": "greedy_risk_per_estimated_second",
        "risk_score_source": "historical_training_baseline",
        "duration_source": "request_supplied",
        "training_executions": len(rows),
        "predictions": [
            {
                "test_id": item.test_id,
                "risk_score": item.risk_score,
                "historical_executions": baseline.history[
                    (request.repository, item.test_id)
                ][1],
            }
            for item in candidates
        ],
    }


@router.get("/historical-tests", dependencies=[Depends(research_only)])
def get_historical_tests(
    repository: str,
    limit: int = 50,
):
    if not repository or len(repository) > 256:
        raise HTTPException(status_code=422, detail="Invalid repository")

    if not 1 <= limit <= 200:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 200")

    root = Path(__file__).resolve().parents[3]
    database = root / "data/processed/history/quantci_history.sqlite3"
    manifest_path = root / "results/history/chronological_split_v2.json"

    if (not database_url() and not database.is_file()) or not manifest_path.is_file():
        raise HTTPException(
            status_code=503,
            detail="Historical training data is unavailable",
        )

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        commit_shas = manifest["repositories"][repository]["train"]["commit_shas"]
    except OSError:
        raise HTTPException(
            status_code=503, detail="Historical training data is unavailable"
        ) from None
    except KeyError, TypeError, ValueError:
        raise HTTPException(
            status_code=422,
            detail="Repository has no configured training partition",
        )

    if not commit_shas:
        raise HTTPException(
            status_code=422,
            detail="Training partition is empty",
        )

    try:
        with history_connection(database) as connection:
            rows = connection.execute(
                text("""
                SELECT
                    test_id,
                    COUNT(*) AS executions,
                    SUM(failed) AS failures,
                    AVG(
                        CASE
                            WHEN duration_seconds > 0
                            THEN duration_seconds
                            ELSE NULL
                        END
                    ) AS average_duration
                FROM ci_executions
                WHERE project = :repository
                AND commit_sha IN :commits
                GROUP BY test_id
                ORDER BY executions DESC, test_id
                LIMIT :limit
                """).bindparams(bindparam("commits", expanding=True)),
                {"repository": repository, "commits": commit_shas, "limit": limit},
            ).fetchall()

            duration_rows = connection.execute(
                text("""
                SELECT duration_seconds
                FROM ci_executions
                WHERE project = :repository
                  AND commit_sha IN :commits
                  AND duration_seconds > 0
                ORDER BY duration_seconds
                """).bindparams(bindparam("commits", expanding=True)),
                {"repository": repository, "commits": commit_shas},
            ).fetchall()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Historical database could not be read",
        )

    durations = [float(row[0]) for row in duration_rows]

    if not durations:
        raise HTTPException(
            status_code=503,
            detail="No positive durations available in training data",
        )

    middle = len(durations) // 2

    training_median_duration = (
        durations[middle]
        if len(durations) % 2
        else (durations[middle - 1] + durations[middle]) / 2
    )

    tests = []

    for test_id, executions, failures, average_duration in rows:
        tests.append(
            {
                "test_id": test_id,
                "historical_executions": executions,
                "historical_failures": failures,
                "risk_score": (failures + 1) / (executions + 2),
                "estimated_duration": (
                    float(average_duration)
                    if average_duration is not None and average_duration > 0
                    else training_median_duration
                ),
            }
        )

    return {
        "repository": repository,
        "risk_score_source": "historical_training_baseline",
        "duration_source": "training_mean_or_training_median",
        "tests": tests,
        "returned_count": len(tests),
    }
