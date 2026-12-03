import hashlib
from dataclasses import asdict
from datetime import timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, or_, select, update
from sqlalchemy.engine import Engine

from backend.app.continuous.auth import Principal, repository_access, utcnow
from backend.app.continuous.junit import parse_junit
from backend.app.continuous.schemas import ReportInput
from backend.app.continuous.tables import (
    executions,
    optimizations,
    receipts,
    repositories,
    runs,
    test_cases,
)


def ingest(
    engine: Engine,
    principal: Principal,
    repository_id: UUID,
    payload: ReportInput,
    *,
    source_type: str = "live_ci_report",
    source_metadata: dict | None = None,
) -> dict:
    received = utcnow()
    if payload.run.completed_at > received + timedelta(minutes=5):
        raise HTTPException(422, "Run timestamps cannot be in the future")
    try:
        records = parse_junit(payload.xml.encode("utf-8"), payload.test_attempt)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    checksum = hashlib.sha256(
        str(payload.test_attempt).encode() + b"\0" + payload.xml.encode("utf-8")
    ).hexdigest()
    metadata_checksum = hashlib.sha256(
        payload.run.model_dump_json().encode()
    ).hexdigest()
    with engine.begin() as connection:
        repository = repository_access(
            connection, principal, repository_id, "reports", lock=True
        )
        if repository["status"] != "active":
            raise HTTPException(409, "Repository is archived")
        if payload.run.optimization_id is not None:
            optimization = (
                connection.execute(
                    select(optimizations).where(
                        optimizations.c.id == payload.run.optimization_id,
                        optimizations.c.repository_id == repository_id,
                    )
                )
                .mappings()
                .first()
            )
            if (
                optimization is None
                or optimization["commit_sha"] != payload.run.commit_sha
                or optimization["selected_at"] > payload.run.started_at
            ):
                raise HTTPException(
                    422,
                    "Recommendation must belong to this repository and commit and precede execution",
                )
        run_values = payload.run.model_dump()
        run_values.update(source_type=source_type, source_metadata=source_metadata)
        run = (
            connection.execute(
                select(runs).where(
                    runs.c.repository_id == repository_id,
                    runs.c.external_id == payload.run.external_id,
                    runs.c.workflow_attempt == payload.run.workflow_attempt,
                    runs.c.job == payload.run.job,
                )
            )
            .mappings()
            .first()
        )
        if run:
            if any(run[key] != value for key, value in run_values.items()):
                raise HTTPException(
                    409, "Run metadata conflicts with an earlier submission"
                )
            run = dict(run)
        else:
            run = {
                **run_values,
                "id": uuid4(),
                "repository_id": repository_id,
                "received_at": received,
                "status": "completed"
                if payload.run.exit_code in (0, 1)
                else "incomplete",
                "complete": False,
            }
            connection.execute(runs.insert().values(**run))
        existing = (
            connection.execute(
                select(receipts).where(
                    receipts.c.run_id == run["id"],
                    or_(
                        receipts.c.report_key == payload.report_id,
                        receipts.c.checksum == checksum,
                    ),
                )
            )
            .mappings()
            .first()
        )
        if existing:
            if (
                existing["checksum"] != checksum
                or existing["metadata_checksum"] != metadata_checksum
            ):
                raise HTTPException(
                    409, "Report identifier was already used for different content"
                )
            return {
                "receipt_id": existing["id"],
                "run_id": run["id"],
                "status": "duplicate",
                "inserted_executions": 0,
                "report_executions": existing["record_count"],
                "run_complete": run["complete"],
            }
        receipt_id = uuid4()
        connection.execute(
            receipts.insert().values(
                id=receipt_id,
                repository_id=repository_id,
                run_id=run["id"],
                report_key=payload.report_id,
                checksum=checksum,
                metadata_checksum=metadata_checksum,
                record_count=len(records),
                status="processed",
                received_at=received,
                completed_at=received,
            )
        )
        identities = list({record.canonical_id for record in records})
        known = {
            record["canonical_id"]: dict(record)
            for record in connection.execute(
                select(test_cases).where(
                    test_cases.c.repository_id == repository_id,
                    test_cases.c.canonical_id.in_(identities),
                )
            ).mappings()
        }
        new_cases = []
        for record in records:
            if record.canonical_id not in known:
                case = {
                    key: value
                    for key, value in asdict(record).items()
                    if key
                    in {
                        "canonical_id",
                        "framework",
                        "name",
                        "class_name",
                        "file_path",
                        "parameter_id",
                    }
                }
                case.update(
                    id=uuid4(),
                    repository_id=repository_id,
                    first_observed_at=payload.run.completed_at,
                    last_observed_at=payload.run.completed_at,
                    active=True,
                    critical=False,
                )
                known[record.canonical_id] = case
                new_cases.append(case)
        if new_cases:
            connection.execute(test_cases.insert(), new_cases)
        connection.execute(
            update(test_cases)
            .where(
                test_cases.c.repository_id == repository_id,
                test_cases.c.canonical_id.in_(identities),
            )
            .values(
                last_observed_at=func.greatest(
                    test_cases.c.last_observed_at, payload.run.completed_at
                ),
                first_observed_at=func.least(
                    test_cases.c.first_observed_at, payload.run.completed_at
                ),
            )
        )
        previous = {
            (record["test_case_id"], record["attempt"]): record
            for record in connection.execute(
                select(executions).where(executions.c.run_id == run["id"])
            ).mappings()
        }
        additions = []
        for record in records:
            test_id = known[record.canonical_id]["id"]
            existing_execution = previous.get((test_id, record.attempt))
            if existing_execution:
                if (
                    existing_execution["status"] != record.status
                    or existing_execution["duration_seconds"] != record.duration_seconds
                ):
                    raise HTTPException(
                        409, "Conflicting execution; use a distinct retry attempt"
                    )
                continue
            additions.append(
                {
                    "repository_id": repository_id,
                    "run_id": run["id"],
                    "test_case_id": test_id,
                    "receipt_id": receipt_id,
                    "attempt": record.attempt,
                    "status": record.status,
                    "duration_seconds": record.duration_seconds,
                    "observed_at": payload.run.completed_at,
                    "available_at": received,
                }
            )
        if additions:
            connection.execute(executions.insert(), additions)
        count = connection.execute(
            select(func.count(func.distinct(executions.c.test_case_id))).where(
                executions.c.run_id == run["id"]
            )
        ).scalar_one()
        unknown = connection.execute(
            select(func.count())
            .select_from(executions)
            .where(executions.c.run_id == run["id"], executions.c.status == "unknown")
        ).scalar_one()
        complete = (
            source_type == "live_ci_report"
            and payload.run.expected_tests is not None
            and count == payload.run.expected_tests
            and payload.run.exit_code in (0, 1)
            and not unknown
        )
        if (
            payload.run.expected_tests is not None
            and count > payload.run.expected_tests
        ):
            raise HTTPException(
                422, "Report contains more tests than the declared discovery count"
            )
        connection.execute(
            update(runs).where(runs.c.id == run["id"]).values(complete=complete)
        )
        connection.execute(
            update(repositories)
            .where(repositories.c.id == repository_id)
            .values(last_ingested_at=received, updated_at=received)
        )
        return {
            "receipt_id": receipt_id,
            "run_id": run["id"],
            "status": "processed",
            "inserted_executions": len(additions),
            "report_executions": len(records),
            "run_complete": bool(complete),
        }
