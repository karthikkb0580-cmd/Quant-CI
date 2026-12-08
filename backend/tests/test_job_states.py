import pytest

from backend.app.continuous.job_states import (
    JobStatus,
    can_transition,
    is_terminal,
    recovery_status,
)


@pytest.mark.parametrize(
    "current,target",
    [
        ("queued", "running"),
        ("queued", "cancelled"),
        ("running", "completed"),
        ("running", "failed"),
        ("running", "cancelled"),
        ("running", "queued"),
    ],
)
def test_valid_transition(current, target):
    assert can_transition(current, target)


@pytest.mark.parametrize(
    "current,target",
    [
        ("queued", "completed"),
        ("completed", "running"),
        ("failed", "running"),
        ("cancelled", "running"),
        ("completed", "queued"),
        ("running", "running"),
    ],
)
def test_invalid_transition(current, target):
    assert not can_transition(current, target)


@pytest.mark.parametrize(
    "status",
    ["completed", "failed", "cancelled"],
)
def test_terminal_status(status):
    assert is_terminal(status)


@pytest.mark.parametrize("status", ["queued", "running"])
def test_active_status(status):
    assert not is_terminal(status)


def test_recover_interrupted_job():
    assert recovery_status(1, 3) == JobStatus.QUEUED


def test_exhausted_attempts():
    assert recovery_status(3, 3) == JobStatus.FAILED


def test_invalid_attempt_limits():
    with pytest.raises(ValueError):
        recovery_status(-1, 3)
