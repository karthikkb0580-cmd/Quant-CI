from dataclasses import dataclass


@dataclass(frozen=True)
class TestCandidate:
    test_id: str
    risk_score: float
    estimated_duration: float


TestCandidate.__test__ = False

def optimize_tests(candidates, budget_seconds):
    if budget_seconds < 0:
        raise ValueError("Budget cannot be negative")

    for candidate in candidates:
        if not 0 <= candidate.risk_score <= 1:
            raise ValueError("Invalid risk score")
        if candidate.estimated_duration <= 0:
            raise ValueError("Estimated duration must be positive")

    ranked = sorted(
        candidates,
        key=lambda candidate: (
            -(candidate.risk_score / candidate.estimated_duration),
            -candidate.risk_score,
            candidate.test_id,
        ),
    )

    selected = []
    used_seconds = 0.0

    for candidate in ranked:
        if used_seconds + candidate.estimated_duration <= budget_seconds:
            selected.append(candidate)
            used_seconds += candidate.estimated_duration

    return {
        "selected_tests": [candidate.test_id for candidate in selected],
        "selected_count": len(selected),
        "estimated_duration_seconds": used_seconds,
        "budget_seconds": budget_seconds,
        "budget_utilization": (
            used_seconds / budget_seconds if budget_seconds else 0.0
        ),
        "total_candidates": len(candidates),
    }
