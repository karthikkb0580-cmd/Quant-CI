import math
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class TestCandidate:
    test_id: str
    risk_score: float
    estimated_duration: float


TestCandidate.__test__ = False


def optimize_tests(candidates, budget_seconds):
    if not math.isfinite(budget_seconds) or budget_seconds < 0:
        raise ValueError("Budget must be finite and nonnegative")

    for candidate in candidates:
        if (
            not math.isfinite(candidate.risk_score)
            or not 0 <= candidate.risk_score <= 1
        ):
            raise ValueError("Invalid risk score")
        if (
            not math.isfinite(candidate.estimated_duration)
            or candidate.estimated_duration <= 0
        ):
            raise ValueError("Estimated duration must be positive")

    ranked = sorted(
        candidates,
        key=lambda candidate: (
            -(
                Decimal(str(candidate.risk_score))
                / Decimal(str(candidate.estimated_duration))
            ),
            -candidate.risk_score,
            candidate.test_id,
        ),
    )

    selected = []
    used_seconds = Decimal(0)

    for candidate in ranked:
        proposed_duration = used_seconds + Decimal(str(candidate.estimated_duration))
        # Round the aggregate once to the API's float representation; never add budget slack.
        if float(proposed_duration) <= budget_seconds:
            selected.append(candidate)
            used_seconds = proposed_duration

    return {
        "selected_tests": [candidate.test_id for candidate in selected],
        "selected_count": len(selected),
        "estimated_duration_seconds": float(used_seconds),
        "budget_seconds": budget_seconds,
        "budget_utilization": (
            float(used_seconds) / budget_seconds if budget_seconds else 0.0
        ),
        "total_candidates": len(candidates),
    }
