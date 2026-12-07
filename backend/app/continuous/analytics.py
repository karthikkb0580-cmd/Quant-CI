from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.engine import Connection

from backend.app.continuous.tables import (
    executions,
    optimizations,
    receipts,
    runs,
    selections,
    test_cases,
)


def shadow_analytics(
    connection: Connection, repository_id: UUID, before: datetime
) -> dict:
    query = select(
        runs.c.id.label("run_id"),
        runs.c.complete,
        runs.c.mode.label("run_mode"),
        runs.c.started_at,
        runs.c.completed_at,
        optimizations.c.id.label("optimization_id"),
        optimizations.c.selected_at,
        optimizations.c.candidate_count,
        optimizations.c.selected_count,
        optimizations.c.status,
        optimizations.c.estimated_duration,
        optimizations.c.budget_seconds,
        optimizations.c.response["candidate_duration"]
        .as_float()
        .label("candidate_duration"),
    )
    query = query.join(
        optimizations,
        and_(
            runs.c.optimization_id == optimizations.c.id,
            runs.c.repository_id == optimizations.c.repository_id,
        ),
    )
    query = (
        query.where(
            runs.c.repository_id == repository_id,
            runs.c.completed_at < before,
            runs.c.received_at < before,
            optimizations.c.selected_at < before,
        )
        .order_by(runs.c.completed_at.desc(), runs.c.id)
        .limit(100)
    )
    items = []
    seen = set()
    total_failures = total_caught = 0
    evaluated = 0
    for run in connection.execute(query).mappings():
        if run["optimization_id"] in seen:
            continue
        seen.add(run["optimization_id"])
        latest_receipt = connection.scalar(
            select(func.max(receipts.c.received_at)).where(
                receipts.c.run_id == run["run_id"]
            )
        )
        actual = select(
            test_cases.c.canonical_id,
            func.bool_or(executions.c.status == "failed").label("failed"),
            func.bool_and(executions.c.status.in_(("passed", "failed"))).label(
                "eligible"
            ),
        )
        actual = (
            actual.join(test_cases, executions.c.test_case_id == test_cases.c.id)
            .where(
                executions.c.run_id == run["run_id"],
                executions.c.repository_id == repository_id,
                executions.c.available_at < before,
                executions.c.observed_at < before,
            )
            .group_by(test_cases.c.canonical_id)
            .subquery()
        )
        counts = (
            connection.execute(
                select(
                    func.count().label("observed"),
                    func.count()
                    .filter(selections.c.canonical_id.is_not(None))
                    .label("matched"),
                    func.count()
                    .filter(actual.c.eligible.is_(False))
                    .label("ineligible"),
                    func.count().filter(actual.c.failed).label("failures"),
                    func.count()
                    .filter(and_(actual.c.failed, selections.c.selected))
                    .label("caught"),
                ).select_from(
                    actual.outerjoin(
                        selections,
                        and_(
                            selections.c.optimization_id == run["optimization_id"],
                            selections.c.canonical_id == actual.c.canonical_id,
                        ),
                    )
                )
            )
            .mappings()
            .one()
        )
        limitations = []

        if not run["complete"]:
            limitations.append("Incomplete execution report")

        if run["run_mode"] not in ("full", "shadow"):
            limitations.append("Full-suite outcomes required")

        if run["status"] != "feasible":
            limitations.append(f"Recommendation is {run['status']}")

        if run["selected_at"] > run["started_at"]:
            limitations.append("Recommendation was generated after execution started")

        if latest_receipt is None or latest_receipt >= before:
            limitations.append(
                "Report receipt is unavailable or outside the evaluation window"
            )

        if counts["observed"] != run["candidate_count"]:
            limitations.append(
                f"Observed {counts['observed']} of "
                f"{run['candidate_count']} candidate tests"
            )

        if counts["observed"] != counts["matched"]:
            limitations.append(
                "Execution test identities do not match recommendation candidates"
            )

        if counts["ineligible"]:
            limitations.append(
                f"{counts['ineligible']} tests have unresolved, skipped, "
                "or error outcomes"
            )

        valid = not limitations
        item = {
            "run_id": run["run_id"],
            "optimization_id": run["optimization_id"],
            "completed_at": run["completed_at"],
            "evaluable": valid,
            "observed_tests": counts["observed"],
            "candidate_count": run["candidate_count"],
            "selected_count": run["selected_count"],
            "observed_failures": counts["failures"] if valid else None,
            "caught_failures": counts["caught"] if valid else None,
            "missed_failures": counts["failures"] - counts["caught"] if valid else None,
            "failure_recall": counts["caught"] / counts["failures"]
            if valid and counts["failures"]
            else None,
            "failure_precision": counts["caught"] / run["selected_count"]
            if valid and run["selected_count"]
            else None,
            "selection_rate": run["selected_count"] / run["candidate_count"],
            "estimated_runtime_reduction": 1
            - run["estimated_duration"] / run["candidate_duration"]
            if valid
            and run["candidate_duration"]
            and run["estimated_duration"] is not None
            else None,
            "budget_compliant": run["estimated_duration"] is not None
            and run["estimated_duration"] <= run["budget_seconds"],
            "limitation": "; ".join(limitations) if limitations else None,
        }
        if valid:
            evaluated += 1
            total_failures += counts["failures"]
            total_caught += counts["caught"]
        items.append(item)
    return {
        "items": items,
        "evaluated_runs": evaluated,
        "linked_runs": len(items),
        "observed_failures": total_failures if evaluated else None,
        "caught_failures": total_caught if evaluated else None,
        "missed_failures": total_failures - total_caught if evaluated else None,
        "failure_recall": total_caught / total_failures if total_failures else None,
        "window_limit": 100,
        "as_of": before,
        "actual_ci_runtime_savings": None,
    }
