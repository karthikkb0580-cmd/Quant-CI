import hashlib
import time
from datetime import timedelta
from fnmatch import fnmatch

from fastapi import HTTPException
from sqlalchemy import select, text, update
from sqlalchemy.exc import SQLAlchemyError

from backend.app.continuous.auth import repository_access, utcnow
from backend.app.continuous.collection_tables import collections
from backend.app.continuous.ingestion import ingest
from backend.app.continuous.schemas import ReportInput, RunMetadata
from backend.app.continuous.tables import credentials, repositories
from integrations.python_collector.artifact_reader import reports
from integrations.python_collector.github_client import CollectionError, GitHubClient

COLLECTION_LOCK = 817430502


def discover(client, slug):
    metadata = client.get(f"/repos/{slug}")
    workflows = list(client.pages(f"/repos/{slug}/actions/workflows", "workflows", 100))
    return {
        "id": str(metadata["id"]),
        "default_branch": metadata["default_branch"],
        "visibility": "private" if metadata.get("private") else "public",
        "language": metadata.get("language"),
        "created_at": metadata.get("created_at"),
        "updated_at": metadata.get("updated_at"),
        "checked_at": utcnow().isoformat(),
        "workflows": [
            {key: workflow.get(key) for key in ("id", "name", "path", "state")}
            for workflow in workflows
        ],
        "integration_authority": "read_access_only",
    }


def collect(engine, principal, repository_id, collection_id, token=None, client=None):
    client = client or GitHubClient(token)
    started = time.monotonic()

    def save(**values):
        with engine.begin() as connection:
            connection.execute(
                update(collections)
                .where(collections.c.id == collection_id)
                .values(updated_at=utcnow(), **values)
            )

    def cancelled():
        if time.monotonic() - started > 840:
            raise CollectionError(
                "collection_time_limit", "Resume the checkpoint to continue collection"
            )
        with engine.connect() as connection:
            repository = repository_access(
                connection, principal, repository_id, "reports"
            )
            credential = (
                connection.execute(
                    select(credentials).where(
                        credentials.c.id == principal.credential_id
                    )
                )
                .mappings()
                .first()
            )
            if (
                repository["status"] != "active"
                or credential is None
                or credential["revoked_at"] is not None
                or credential["expires_at"] <= utcnow()
            ):
                raise CollectionError(
                    "access_denied", "Collection authorization is no longer valid"
                )
            return connection.scalar(
                select(collections.c.cancel_requested).where(
                    collections.c.id == collection_id
                )
            )

    with engine.connect() as lock:
        acquired = lock.scalar(
            text("SELECT pg_try_advisory_lock(:key)"), {"key": COLLECTION_LOCK}
        )
        lock.commit()
        if not acquired:
            save(status="temporarily_unavailable", error_code="collector_busy")
            return
        try:
            with engine.connect() as connection:
                repository = repository_access(
                    connection, principal, repository_id, "reports"
                )
                job = dict(
                    connection.execute(
                        select(collections).where(collections.c.id == collection_id)
                    )
                    .mappings()
                    .one()
                )
            if repository["status"] != "active":
                raise CollectionError("repository_archived", "Repository is archived")
            options = job["options"]
            checkpoint = job["checkpoint"]
            summary = job["summary"]
            slug = f"{repository['repository_owner']}/{repository['name']}"
            save(status="collecting", error_code=None)
            if cancelled():
                save(status="cancelled")
                return
            metadata = discover(client, slug)
            if (
                repository["external_id"]
                and repository["external_id"] != metadata["id"]
            ):
                raise CollectionError(
                    "repository_identity_changed", "GitHub repository identity changed"
                )
            with engine.begin() as connection:
                connection.execute(
                    update(repositories)
                    .where(repositories.c.id == repository_id)
                    .values(
                        external_id=metadata["id"],
                        default_branch=metadata["default_branch"],
                        github_metadata=metadata,
                    )
                )
            if "runs" not in checkpoint:
                since = (
                    job["created_at"] - timedelta(days=options["history_days"])
                ).isoformat()
                discovered = list(
                    client.pages(
                        f"/repos/{slug}/actions/runs",
                        "workflow_runs",
                        options["max_runs"],
                        {"status": "completed", "created": f">={since}"},
                    )
                )
                keys = (
                    "id",
                    "workflow_id",
                    "run_attempt",
                    "head_sha",
                    "head_branch",
                    "event",
                    "conclusion",
                    "created_at",
                    "run_started_at",
                    "updated_at",
                )
                checkpoint = {
                    "runs": [{key: run.get(key) for key in keys} for run in discovered],
                    "completed": {},
                }
                summary["discovered_runs"] = len(discovered)
                summary["run_limit_reached"] = len(discovered) == options["max_runs"]
                save(checkpoint=checkpoint, summary=summary)
            from integrations.python_collector.diagnostics import collection_diagnostics

            completed = checkpoint["completed"]
            summary.update(collection_diagnostics(completed))
            examined = 0
            for run in checkpoint["runs"]:
                if cancelled():
                    save(status="cancelled")
                    return
                artifacts = client.pages(
                    f"/repos/{slug}/actions/runs/{int(run['id'])}/artifacts",
                    "artifacts",
                    options["max_artifacts"],
                )
                for artifact in artifacts:
                    if examined >= options["max_artifacts"]:
                        summary["artifact_limit_reached"] = True
                        break
                    artifact_id = str(int(artifact["id"]))
                    if artifact_id in completed:
                        continue
                    examined += 1
                    if cancelled():
                        save(status="cancelled")
                        return
                    status, count = "not_a_report", 0
                    if any(
                        fnmatch(
                            str(artifact.get("name", "")).casefold(), pattern.casefold()
                        )
                        for pattern in options["artifact_patterns"]
                    ):
                        if artifact.get("expired"):
                            status = "expired"
                        elif (run.get("run_attempt") or 1) != 1:
                            status = "ambiguous_attempt"
                        elif options["dry_run"]:
                            status = "discovered"
                        else:
                            try:
                                status = "no_junit_reports"
                                for name, xml in reports(
                                    client.artifact(slug, int(artifact_id))
                                ):
                                    if cancelled():
                                        save(status="cancelled")
                                        return
                                    report_hash = hashlib.sha256(
                                        name.encode()
                                    ).hexdigest()
                                    payload = ReportInput(
                                        report_id=f"github:{artifact_id}:{report_hash}",
                                        run=RunMetadata(
                                            external_id=f"github:{run['id']}",
                                            workflow_attempt=1,
                                            job=f"unattributed:{artifact_id}:{report_hash}",
                                            commit_sha=run["head_sha"],
                                            branch=run.get("head_branch") or "unknown",
                                            started_at=run.get("run_started_at")
                                            or run["created_at"],
                                            completed_at=run["updated_at"],
                                            mode="unknown",
                                            exit_code=None,
                                        ),
                                        xml=xml,
                                    )
                                    result = ingest(
                                        engine,
                                        principal,
                                        repository_id,
                                        payload,
                                        source_type="historical_github_artifact",
                                        source_metadata={
                                            "workflow_id": run["workflow_id"],
                                            "workflow_run_id": run["id"],
                                            "artifact_id": artifact_id,
                                            "report_path_hash": report_hash,
                                            "job_identity": None,
                                            "completeness": "unverified",
                                            "timestamp_provenance": "workflow_updated_at",
                                            "event": run.get("event"),
                                            "workflow_conclusion": run.get(
                                                "conclusion"
                                            ),
                                            "identity_provenance": "quantci.nodeid_or_junit_metadata",
                                        },
                                    )
                                    count += result["report_executions"]
                                    status = "processed"
                            except CollectionError as error:
                                if error.code in {
                                    "authentication_required",
                                    "access_denied",
                                    "rate_limited",
                                    "network_error",
                                    "github_unavailable",
                                }:
                                    raise
                                status = error.code
                            except HTTPException, ValueError, KeyError, TypeError:
                                status = "invalid_report"
                    completed[artifact_id] = {"status": status, "observations": count}
                    summary.update(
                        examined_artifacts=len(completed),
                        processed_artifacts=sum(
                            item["status"] == "processed" for item in completed.values()
                        ),
                        report_observations=sum(
                            item["observations"] for item in completed.values()
                        ),
                        skipped_artifacts=sum(
                            item["status"] != "processed" for item in completed.values()
                        ),
                    )
                    summary.update(collection_diagnostics(completed))
                    save(checkpoint=checkpoint, summary=summary)
                if examined >= options["max_artifacts"]:
                    summary["artifact_limit_reached"] = True
                    break
            issues = any(
                item["status"] not in ("processed", "not_a_report", "discovered")
                for item in completed.values()
            )
            state = (
                "discovery_completed"
                if options["dry_run"]
                else (
                    "partially_completed"
                    if issues
                    or summary.get("run_limit_reached")
                    or summary.get("artifact_limit_reached")
                    else "completed"
                    if summary.get("processed_artifacts")
                    else "no_downloadable_reports"
                )
            )
            summary.update(collection_diagnostics(completed))
            save(status=state, summary=summary)
        except CollectionError as error:
            save(
                status="authentication_required"
                if error.code in ("authentication_required", "access_denied")
                else "temporarily_unavailable",
                error_code=error.code,
            )
        except HTTPException, SQLAlchemyError, ValueError, KeyError, TypeError, OSError:
            save(status="temporarily_unavailable", error_code="collection_failed")
        finally:
            lock.execute(
                text("SELECT pg_advisory_unlock(:key)"), {"key": COLLECTION_LOCK}
            )
            lock.commit()
