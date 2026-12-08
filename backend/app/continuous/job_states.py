from enum import StrEnum


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TRANSITIONS = {
    JobStatus.QUEUED: {
        JobStatus.RUNNING,
        JobStatus.CANCELLED,
    },
    JobStatus.RUNNING: {
        JobStatus.COMPLETED,
        JobStatus.FAILED,
        JobStatus.CANCELLED,
        JobStatus.QUEUED,
    },
    JobStatus.COMPLETED: set(),
    JobStatus.FAILED: set(),
    JobStatus.CANCELLED: set(),
}


def can_transition(current, target):
    return JobStatus(target) in TRANSITIONS[JobStatus(current)]


def is_terminal(status):
    return JobStatus(status) in {
        JobStatus.COMPLETED,
        JobStatus.FAILED,
        JobStatus.CANCELLED,
    }


def recovery_status(attempts, max_attempts):
    if attempts < 0 or max_attempts < 1:
        raise ValueError("Invalid attempt limits")

    if attempts >= max_attempts:
        return JobStatus.FAILED

    return JobStatus.QUEUED
