import math
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import Double, Numeric, and_, case, cast, func, select
from sqlalchemy.engine import Connection

from backend.app.continuous.analytics import shadow_analytics
from backend.app.continuous.schemas import Policy
from backend.app.continuous.tables import executions, receipts, runs, test_cases


def visible_history(repository_id: UUID, before: datetime) -> tuple:
    return (
        executions.c.repository_id == repository_id,
        executions.c.available_at < before,
        executions.c.observed_at < before,
    )


def test_statistics(
    connection: Connection,
    repository: dict,
    before: datetime,
    identifiers: list[str] | None = None,
    offset: int = 0,
    limit: int = 100,
) -> list[dict]:
    policy = Policy.model_validate(repository["policy"])
    eligible = executions.c.status.in_(("passed", "failed"))
    duration_ok = and_(eligible, executions.c.duration_seconds > 0)
    columns = [executions.c.test_case_id, func.count().label("total_executions")]
    columns.extend(
        func.count().filter(executions.c.status == status).label(status)
        for status in ("passed", "failed", "error", "skipped", "unknown")
    )
    columns.extend(
        [
            func.avg(cast(executions.c.duration_seconds, Numeric))
            .filter(duration_ok)
            .cast(Double)
            .label("average_duration"),
            func.percentile_cont(0.5)
            .within_group(executions.c.duration_seconds)
            .filter(duration_ok)
            .label("median_duration"),
            func.count().filter(duration_ok).label("duration_observations"),
            func.max(executions.c.observed_at).label("last_execution_at"),
            func.max(executions.c.observed_at)
            .filter(executions.c.status == "failed")
            .label("last_failure_at"),
            func.count()
            .filter(
                and_(
                    executions.c.status == "failed",
                    executions.c.observed_at >= before - timedelta(days=30),
                )
            )
            .label("recent_failures"),
        ]
    )
    aggregate = (
        select(*columns)
        .where(*visible_history(repository["id"], before))
        .group_by(executions.c.test_case_id)
        .subquery()
    )
    query = select(
        test_cases.c.canonical_id,
        test_cases.c.critical,
        test_cases.c.file_path,
        test_cases.c.framework,
        *[column for column in aggregate.c if column.key != "test_case_id"],
    ).join(aggregate, test_cases.c.id == aggregate.c.test_case_id)
    query = query.where(test_cases.c.repository_id == repository["id"])
    if identifiers is not None:
        query = query.where(test_cases.c.canonical_id.in_(identifiers))
    query = query.order_by(test_cases.c.canonical_id).offset(offset).limit(limit)
    result = []
    for row in connection.execute(query).mappings():
        record = dict(row)
        observations = record["passed"] + record["failed"]
        alpha = record["failed"] + policy.alpha
        beta = record["passed"] + policy.beta
        duration = (
            max(record["average_duration"] or 0, record["median_duration"] or 0) or None
        )
        record.update(
            identity_provenance="quantci.nodeid"
            if record["framework"] == "pytest"
            else "junit_metadata",
            identity_confidence="exact"
            if record["framework"] == "pytest"
            else "reconstructed",
            eligible_executions=observations,
            failure_probability=alpha / (alpha + beta),
            posterior_standard_deviation=math.sqrt(
                alpha * beta / ((alpha + beta) ** 2 * (alpha + beta + 1))
            ),
            estimated_duration=duration,
            limited_history=observations < policy.minimum_test_observations,
            estimator="beta_binomial_v1",
            as_of=before,
        )
        result.append(record)
    return result


def history_summary(connection: Connection, repository: dict, before: datetime) -> dict:
    eligible = executions.c.status.in_(("passed", "failed"))
    result = dict(
        connection.execute(
            select(
                func.count().label("executions"),
                func.count(func.distinct(executions.c.test_case_id)).label(
                    "observed_tests"
                ),
                func.count().filter(eligible).label("eligible_executions"),
                func.count().filter(executions.c.status == "failed").label("failures"),
                func.count(
                    func.distinct(
                        case(
                            (
                                and_(eligible, executions.c.duration_seconds > 0),
                                executions.c.test_case_id,
                            )
                        )
                    )
                ).label("tests_with_durations"),
                func.max(executions.c.observed_at).label("last_execution_at"),
            ).where(*visible_history(repository["id"], before))
        )
        .mappings()
        .one()
    )
    last_receipt = (
        select(
            receipts.c.run_id, func.max(receipts.c.received_at).label("last_received")
        )
        .group_by(receipts.c.run_id)
        .subquery()
    )
    full = and_(runs.c.mode.in_(("full", "shadow")), runs.c.complete.is_(True))
    run_summary = (
        connection.execute(
            select(
                func.count().filter(full).label("full_runs"),
                func.max(runs.c.completed_at).filter(full).label("last_full_run_at"),
            )
            .join(last_receipt, last_receipt.c.run_id == runs.c.id)
            .where(
                runs.c.repository_id == repository["id"],
                runs.c.completed_at < before,
                last_receipt.c.last_received < before,
            )
        )
        .mappings()
        .one()
    )
    result.update(dict(run_summary))
    result["duration_coverage"] = (
        result["tests_with_durations"] / result["observed_tests"]
        if result["observed_tests"]
        else None
    )
    result["as_of"] = before
    return result


def readiness(
    connection: Connection,
    repository: dict,
    before: datetime,
    evidence: dict | None = None,
) -> dict:
    policy = Policy.model_validate(repository["policy"])
    summary = history_summary(connection, repository, before)
    if evidence is None:
        evidence = shadow_analytics(connection, repository["id"], before)
    reasons = []

    required_failures = max(
        20,
        policy.minimum_failure_observations,
    )

    evaluated_runs = evidence["evaluated_runs"] if evidence else 0

    observed_failures = evidence["observed_failures"] or 0 if evidence else 0

    recall = evidence["failure_recall"] if evidence else None

    stale = summary["last_execution_at"] is not None and summary[
        "last_execution_at"
    ] < before - timedelta(days=policy.stale_days)

    if not summary["executions"]:
        reasons.append("No execution reports have been ingested")

    if stale:
        reasons.append("Execution history is stale")

    history_reasons = []

    if summary["full_runs"] < policy.minimum_full_runs:
        history_reasons.append(
            f"Verified full-suite runs: "
            f"{summary['full_runs']}/{policy.minimum_full_runs}"
        )

    if summary["eligible_executions"] < policy.minimum_observations:
        history_reasons.append(
            f"Eligible test observations: "
            f"{summary['eligible_executions']}/{policy.minimum_observations}"
        )

    if summary["duration_coverage"] is None or summary["duration_coverage"] < 1:
        history_reasons.append("Some tests have no usable positive duration")

    reasons.extend(history_reasons)

    if evaluated_runs < policy.minimum_shadow_runs:
        reasons.append(
            f"Evaluated shadow runs: {evaluated_runs}/{policy.minimum_shadow_runs}"
        )

    if observed_failures < required_failures:
        reasons.append(
            f"Matched failure observations: {observed_failures}/{required_failures}"
        )

    if recall is None:
        reasons.append(
            "Failure recall is unavailable until matched failures are observed"
        )
    elif recall < policy.minimum_shadow_recall:
        reasons.append(
            f"Failure recall {recall:.1%} is below the required "
            f"{policy.minimum_shadow_recall:.1%}"
        )

    if not summary["executions"]:
        state = "collecting_data"
    elif stale:
        state = "degraded_or_stale"
    elif history_reasons:
        state = "insufficient_history"
    elif reasons:
        state = "shadow_evaluation"
    else:
        state = "ready_for_selective_testing"

    return {
        "state": state,
        "selective_ready": state == "ready_for_selective_testing",
        "reasons": reasons,
        "history": summary,
        "policy": policy.model_dump(),
        "thresholds_are_operator_policy": True,
    }
