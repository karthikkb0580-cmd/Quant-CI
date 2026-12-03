from datetime import timedelta

from sqlalchemy import Date, cast, func, select

from backend.app.continuous.statistics import visible_history
from backend.app.continuous.tables import executions, runs


def data_quality(connection, repository_id, before):
    counts = (
        connection.execute(
            select(
                func.count().label("observations"),
                func.count(executions.c.duration_seconds).label(
                    "duration_observations"
                ),
                func.avg(executions.c.duration_seconds).label(
                    "average_observed_duration"
                ),
                *[
                    func.count().filter(executions.c.status == outcome).label(outcome)
                    for outcome in ("passed", "failed", "error", "skipped", "unknown")
                ],
            ).where(*visible_history(repository_id, before))
        )
        .mappings()
        .one()
    )
    counts = dict(counts)
    eligible = counts["passed"] + counts["failed"]
    counts["historical_failure_rate"] = (
        counts["failed"] / eligible if eligible else None
    )
    counts["duration_coverage"] = (
        counts["duration_observations"] / counts["observations"]
        if counts["observations"]
        else None
    )
    day = cast(func.timezone("UTC", executions.c.observed_at), Date)
    trend = list(
        connection.execute(
            select(
                day.label("day"),
                func.count().label("observations"),
                func.count().filter(executions.c.status == "failed").label("failed"),
                func.count().filter(executions.c.status == "error").label("errors"),
            )
            .where(
                *visible_history(repository_id, before),
                executions.c.observed_at >= before - timedelta(days=30),
            )
            .group_by(day)
            .order_by(day.desc())
            .limit(31)
        ).mappings()
    )
    sources = list(
        connection.execute(
            select(runs.c.source_type, func.count().label("observations"))
            .join(executions, executions.c.run_id == runs.c.id)
            .where(*visible_history(repository_id, before))
            .group_by(runs.c.source_type)
        ).mappings()
    )
    return {
        **counts,
        "daily_outcomes": trend,
        "sources": sources,
        "as_of": before,
        "window_days": 30,
        "completeness_note": "Historical artifacts are unverified and do not count as complete full-suite evidence",
    }
