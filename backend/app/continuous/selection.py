import time
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.engine import Engine

from backend.app.continuous.auth import Principal, repository_access, utcnow
from backend.app.continuous.junit import relative_path
from backend.app.continuous.schemas import Policy, SelectionInput, SelectionView
from backend.app.continuous.statistics import readiness, test_statistics
from backend.app.continuous.tables import optimizations, selections, test_cases
from backend.app.history.optimizer import TestCandidate, optimize_tests


def duration_sum(items: list[dict]) -> float | None:
    if any(item["estimated_duration"] is None for item in items):
        return None
    return float(
        sum((Decimal(str(item["estimated_duration"])) for item in items), Decimal(0))
    )


def estimate_candidates(
    payload: SelectionInput, historical: dict, policy: Policy, before
) -> list[dict]:
    changed_files = {relative_path(path) for path in payload.changed_files}
    estimates = []
    for candidate in payload.candidates:
        previous = historical.get(candidate.canonical_id)
        reasons = []
        if candidate.canonical_id in policy.mandatory_test_ids:
            reasons.append("explicit policy")
        if previous and previous["critical"]:
            reasons.append("critical test")
        if set(candidate.markers) & set(policy.mandatory_markers):
            reasons.append("mandatory marker")
        if set(candidate.categories) & set(policy.mandatory_categories):
            reasons.append("mandatory category")
        if policy.require_new_tests and previous is None:
            reasons.append("new test")
        changed = candidate.changed or (
            candidate.file_path and relative_path(candidate.file_path) in changed_files
        )
        if policy.require_changed_tests and changed:
            reasons.append("modified test")
        if (
            policy.explore_underobserved
            and previous
            and (
                previous["limited_history"]
                or (before - previous["last_execution_at"]).days >= policy.stale_days
            )
        ):
            reasons.append("under-observed or stale test")
        estimates.append(
            {
                "canonical_id": candidate.canonical_id,
                "failure_probability": previous["failure_probability"]
                if previous
                else policy.alpha / (policy.alpha + policy.beta),
                "estimated_duration": previous["estimated_duration"]
                if previous
                else None,
                "eligible_executions": previous["eligible_executions"]
                if previous
                else 0,
                "limited_history": previous["limited_history"] if previous else True,
                "mandatory": bool(reasons),
                "reason": ", ".join(reasons) or "risk per estimated second",
                "selected": False,
                "rank": None,
            }
        )
    return estimates


def choose_tests(
    estimates: list[dict], budget: float, missing_mandatory: set[str]
) -> tuple[list[str], str, list[str]]:
    mandatory = [item for item in estimates if item["mandatory"]]
    mandatory_duration = duration_sum(mandatory)
    chosen = [item["canonical_id"] for item in mandatory]
    if missing_mandatory:
        return (
            chosen,
            "unresolved_mandatory",
            [
                "Mandatory tests are absent from discovery: "
                + ", ".join(sorted(missing_mandatory))
            ],
        )
    if duration_sum(estimates) is None:
        return (
            chosen,
            "unknown_duration",
            [
                "Some candidates have no usable duration; run the full suite to collect history"
            ],
        )
    if mandatory_duration > budget:
        return (
            chosen,
            "budget_infeasible",
            ["Mandatory tests exceed the budget; increase it or run the full suite"],
        )
    remaining = float(Decimal(str(budget)) - Decimal(str(mandatory_duration)))
    optional = [
        TestCandidate(
            item["canonical_id"],
            item["failure_probability"],
            item["estimated_duration"],
        )
        for item in estimates
        if not item["mandatory"]
    ]
    optional_selected = optimize_tests(optional, remaining)["selected_tests"]
    chosen.extend(optional_selected)
    by_id = {item["canonical_id"]: item for item in estimates}
    while (
        optional_selected
        and duration_sum([by_id[identifier] for identifier in chosen]) > budget
    ):
        chosen.remove(optional_selected.pop())
    return chosen, "feasible", []


def recommend(
    engine: Engine, principal: Principal, repository_id: UUID, payload: SelectionInput
) -> dict:
    started = time.perf_counter()
    with engine.begin() as connection:
        repository = repository_access(
            connection, principal, repository_id, "optimize", lock=True
        )
        if repository["status"] != "active":
            raise HTTPException(409, "Repository is archived")
        before = utcnow()
        policy = Policy.model_validate(repository["policy"])
        state = readiness(connection, repository, before)
        ids = [candidate.canonical_id for candidate in payload.candidates]
        historical = {
            row["canonical_id"]: row
            for row in test_statistics(connection, repository, before, ids, limit=10000)
        }
        estimates = estimate_candidates(payload, historical, policy, before)
        missing_mandatory = set(policy.mandatory_test_ids) - set(ids)
        known_critical = set(
            connection.scalars(
                select(test_cases.c.canonical_id).where(
                    test_cases.c.repository_id == repository_id,
                    test_cases.c.critical.is_(True),
                    test_cases.c.active.is_(True),
                )
            )
        )
        missing_mandatory |= known_critical - set(ids)
        chosen, status, warnings = choose_tests(
            estimates, payload.budget_seconds, missing_mandatory
        )
        if not payload.discovery_complete:
            warnings.append("Candidate discovery is not verified complete")
        if not state["selective_ready"]:
            warnings.extend(state["reasons"])
        if payload.changed_files:
            warnings.append(
                "Changed test files are recognized; exact source-to-test impact is not established"
            )
        last_full = state["history"]["last_full_run_at"]
        issued_since_full = connection.scalar(
            select(func.count())
            .select_from(optimizations)
            .where(
                optimizations.c.repository_id == repository_id,
                optimizations.c.selected_at > (last_full or repository["created_at"]),
            )
        )
        periodic_full = (
            last_full is None
            or (before - last_full).total_seconds()
            >= policy.full_suite_max_days * 86400
            or issued_since_full >= policy.full_suite_every - 1
        )
        if periodic_full:
            warnings.append("A periodic complete full-suite run is due")
        execution_mode = (
            "selective"
            if repository["mode"] == "selective"
            and state["selective_ready"]
            and status == "feasible"
            and payload.discovery_complete
            and bool(chosen)
            and not periodic_full
            else "full"
        )
        ranks = {identifier: rank for rank, identifier in enumerate(chosen, 1)}
        for item in estimates:
            item.update(
                selected=item["canonical_id"] in ranks,
                rank=ranks.get(item["canonical_id"]),
            )
        selected_estimates = [item for item in estimates if item["selected"]]
        duration = duration_sum(selected_estimates)
        identifier = uuid4()
        response = SelectionView(
            id=identifier,
            repository_id=repository_id,
            commit_sha=payload.commit_sha,
            selected_at=before,
            algorithm="greedy_risk_per_second",
            estimator="beta_binomial_v1",
            solver_seconds=time.perf_counter() - started,
            status=status,
            operating_mode=repository["mode"],
            execution_mode=execution_mode,
            selected_tests=chosen,
            mandatory_tests=[
                item["canonical_id"] for item in estimates if item["mandatory"]
            ]
            + sorted(missing_mandatory),
            execution_tests=chosen if execution_mode == "selective" else ids,
            candidate_count=len(ids),
            selected_count=len(chosen),
            budget_seconds=payload.budget_seconds,
            estimated_duration=duration,
            candidate_duration=duration_sum(estimates),
            budget_utilization=duration / payload.budget_seconds
            if duration is not None and payload.budget_seconds
            else None,
            expected_failed_tests=sum(
                item["failure_probability"] for item in selected_estimates
            ),
            feasible=status == "feasible",
            warnings=warnings,
            readiness=state,
            candidates=estimates,
        )
        data = response.model_dump(mode="json")
        connection.execute(
            optimizations.insert().values(
                id=identifier,
                repository_id=repository_id,
                commit_sha=payload.commit_sha,
                selected_at=before,
                budget_seconds=payload.budget_seconds,
                algorithm=response.algorithm,
                estimator=response.estimator,
                solver_seconds=response.solver_seconds,
                status=status,
                mode=repository["mode"],
                execution_mode=execution_mode,
                candidate_count=len(ids),
                selected_count=len(chosen),
                estimated_duration=duration,
                objective=response.expected_failed_tests,
                response=data,
            )
        )
        known = dict(
            connection.execute(
                select(test_cases.c.canonical_id, test_cases.c.id).where(
                    test_cases.c.repository_id == repository_id,
                    test_cases.c.canonical_id.in_(ids),
                )
            ).all()
        )
        connection.execute(
            selections.insert(),
            [
                {
                    "optimization_id": identifier,
                    "repository_id": repository_id,
                    "canonical_id": item["canonical_id"],
                    "test_case_id": known.get(item["canonical_id"]),
                    "risk": item["failure_probability"],
                    "estimated_duration": item["estimated_duration"],
                    "rank": item["rank"],
                    "selected": item["selected"],
                    "mandatory": item["mandatory"],
                    "reason": item["reason"],
                }
                for item in estimates
            ],
        )
        return data
