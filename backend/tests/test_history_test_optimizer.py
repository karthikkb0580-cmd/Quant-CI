import pytest

from backend.app.history.test_optimizer import (
    TestCandidate,
    optimize_tests,
)


def test_optimizer_respects_budget():
    candidates = [
        TestCandidate("a", 0.9, 5),
        TestCandidate("b", 0.8, 5),
        TestCandidate("c", 0.2, 5),
    ]

    result = optimize_tests(candidates, 10)

    assert result["selected_count"] == 2
    assert result["estimated_duration_seconds"] <= 10


def test_optimizer_zero_budget():
    candidates = [TestCandidate("a", 0.9, 5)]

    result = optimize_tests(candidates, 0)

    assert result["selected_count"] == 0


def test_optimizer_empty_candidates():
    result = optimize_tests([], 10)

    assert result["selected_count"] == 0


def test_optimizer_rejects_negative_budget():
    with pytest.raises(ValueError):
        optimize_tests([], -1)


def test_optimizer_rejects_invalid_duration():
    with pytest.raises(ValueError):
        optimize_tests([TestCandidate("a", 0.9, 0)], 10)


def test_optimizer_is_deterministic():
    candidates = [
        TestCandidate("b", 0.5, 5),
        TestCandidate("a", 0.5, 5),
    ]

    result = optimize_tests(candidates, 5)

    assert result["selected_tests"] == ["a"]
