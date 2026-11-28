from dataclasses import dataclass


@dataclass(frozen=True)
class ExecutionDecision:
    allowed: bool
    reason: str
    isolation_required: bool


def evaluate_execution(
    *,
    source: str,
    isolated: bool = False,
    network_disabled: bool = False,
    resource_limits: bool = False,
):
    if source not in {"upload", "github"}:
        return ExecutionDecision(
            allowed=False,
            reason="Unknown repository source",
            isolation_required=True,
        )

    if not isolated:
        return ExecutionDecision(
            allowed=False,
            reason="Untrusted code execution requires isolation",
            isolation_required=True,
        )

    if not network_disabled:
        return ExecutionDecision(
            allowed=False,
            reason="Network access must be disabled",
            isolation_required=True,
        )

    if not resource_limits:
        return ExecutionDecision(
            allowed=False,
            reason="CPU, memory and time limits are required",
            isolation_required=True,
        )

    return ExecutionDecision(
        allowed=False,
        reason=(
            "Execution remains disabled until an isolated "
            "runner is implemented and verified"
        ),
        isolation_required=True,
    )
