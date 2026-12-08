from fastapi import HTTPException
from sqlalchemy import func, select

from backend.app.continuous.auth import Principal, repository_access
from backend.app.continuous.tables import credentials


def validate_job_credential(
    connection,
    owner_id,
    credential_id,
    repository_id,
):
    record = (
        connection.execute(
            select(credentials)
            .where(
                credentials.c.id == credential_id,
                credentials.c.owner_id == owner_id,
                credentials.c.repository_id.is_(None),
                credentials.c.revoked_at.is_(None),
                credentials.c.expires_at > func.clock_timestamp(),
            )
            .with_for_update()
        )
        .mappings()
        .one_or_none()
    )

    if record is None:
        raise HTTPException(403, "Background job authorization failed")

    principal = Principal(
        owner_id=record["owner_id"],
        credential_id=record["id"],
        repository_id=record["repository_id"],
        scopes=frozenset(record["scopes"]),
    )

    principal.require_owner()

    repository = repository_access(
        connection,
        principal,
        repository_id,
        lock=True,
    )

    if repository["status"] != "active":
        raise HTTPException(409, "Repository is archived")

    return repository
