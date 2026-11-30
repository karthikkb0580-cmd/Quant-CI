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


from pathlib import Path
import json
import sqlite3

from backend.app.history.failure_baseline import HistoricalFailureBaseline


class HistoricalCandidateInput(BaseModel):
    test_id: str = Field(min_length=1, max_length=1024)
    estimated_duration: float = Field(gt=0)


class HistoricalOptimizationRequest(BaseModel):
    repository: str = Field(min_length=1, max_length=256)
    candidates: list[HistoricalCandidateInput] = Field(min_length=1, max_length=10000)
    budget_seconds: float = Field(ge=0)


@router.post("/select-from-history")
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

    if not database.is_file() or not manifest_path.is_file():
        raise HTTPException(
            status_code=503,
            detail="Historical training data is unavailable",
        )

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        partition = manifest["repositories"][request.repository]["train"]
        commit_shas = partition["commit_shas"]
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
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
    placeholders = ",".join("?" for _ in commit_shas)

    try:
        with sqlite3.connect(
            f"file:{database.as_posix()}?mode=ro",
            uri=True,
        ) as connection:
            rows = connection.execute(
                f"""
                SELECT test_id, failed
                FROM ci_executions
                WHERE project = ?
                AND commit_sha IN ({placeholders})
                ORDER BY observed_at, run_id, test_id
                """,
                [request.repository, *commit_shas],
            ).fetchall()
    except sqlite3.Error:
        raise HTTPException(
            status_code=503,
            detail="Historical database could not be read",
        )

    for test_id, failed in rows:
        baseline.update(request.repository, test_id, failed)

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


@router.get("/historical-tests")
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

    if not database.is_file() or not manifest_path.is_file():
        raise HTTPException(
            status_code=503,
            detail="Historical training data is unavailable",
        )

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        commit_shas = manifest["repositories"][repository]["train"]["commit_shas"]
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        raise HTTPException(
            status_code=422,
            detail="Repository has no configured training partition",
        )

    if not commit_shas:
        raise HTTPException(
            status_code=422,
            detail="Training partition is empty",
        )

    placeholders = ",".join("?" for _ in commit_shas)

    try:
        with sqlite3.connect(
            f"file:{database.as_posix()}?mode=ro",
            uri=True,
        ) as connection:
            rows = connection.execute(
                f"""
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
                WHERE project = ?
                AND commit_sha IN ({placeholders})
                GROUP BY test_id
                ORDER BY executions DESC, test_id
                LIMIT ?
                """,
                [repository, *commit_shas, limit],
            ).fetchall()

            duration_rows = connection.execute(
                f"""
                SELECT duration_seconds
                FROM ci_executions
                WHERE project = ?
                  AND commit_sha IN ({placeholders})
                  AND duration_seconds > 0
                ORDER BY duration_seconds
                """,
                [repository, *commit_shas],
            ).fetchall()
    except sqlite3.Error:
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
