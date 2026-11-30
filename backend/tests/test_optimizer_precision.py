import math
from types import SimpleNamespace

from backend.app.history.test_optimizer import optimize_tests


def test_full_budget_selects_every_candidate():
    durations = [0.1, 0.2, 0.3, 0.4]

    candidates = [
        SimpleNamespace(
            test_id=f"test_{index}",
            risk_score=0.5,
            estimated_duration=duration,
        )
        for index, duration in enumerate(durations)
    ]

    result = optimize_tests(
        candidates,
        math.fsum(durations),
    )

    assert result["selected_count"] == len(candidates)
    assert set(result["selected_tests"]) == {
        candidate.test_id for candidate in candidates
    }


def test_hbase_precision_regression():
    durations = [
        398.8317761615757,
        10.955144262295082,
    ]

    candidates = [
        SimpleNamespace(
            test_id=f"test_{index}",
            risk_score=0.5,
            estimated_duration=duration,
        )
        for index, duration in enumerate(durations)
    ]

    result = optimize_tests(
        candidates,
        math.fsum(durations),
    )

    assert result["selected_count"] == 2


def test_budget_constraint():
    candidates = [
        SimpleNamespace(
            test_id="short",
            risk_score=0.8,
            estimated_duration=2.0,
        ),
        SimpleNamespace(
            test_id="long",
            risk_score=0.9,
            estimated_duration=10.0,
        ),
    ]

    result = optimize_tests(candidates, 5.0)

    assert result["selected_tests"] == ["short"]
    assert result["estimated_duration_seconds"] <= 5.0
