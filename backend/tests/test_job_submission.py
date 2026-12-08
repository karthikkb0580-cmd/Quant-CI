from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select, update

from backend.app.continuous.auth import (
    Principal,
    issue_credential,
    utcnow,
)
from backend.app.continuous.job_auth import validate_job_credential
from backend.app.continuous.job_submission import (
    get_source_job,
    public_job_view,
    submit_source_job,
)
from backend.app.continuous.tables import (
    credentials,
    owners,
    repositories,
)




def test_submit_job(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        job, created = submit_source_job(
            connection, principal, repository_id
        )

        assert created
        assert job["status"] == "queued"
        assert job["owner_id"] == principal.owner_id


def test_duplicate_submission(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        first, created = submit_source_job(
            connection, principal, repository_id
        )

        assert created

        second, created = submit_source_job(
            connection, principal, repository_id
        )

        assert not created
        assert first["id"] == second["id"]


def test_read_job(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        job, _ = submit_source_job(
            connection, principal, repository_id
        )

        result = get_source_job(
            connection,
            principal,
            repository_id,
            job["id"],
        )

        assert result["id"] == job["id"]


def test_unknown_job(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        assert get_source_job(
            connection,
            principal,
            repository_id,
            uuid4(),
        ) is None


def test_revoked_credential(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        connection.execute(
            update(credentials)
            .where(credentials.c.id == principal.credential_id)
            .values(revoked_at=utcnow())
        )

        with pytest.raises(HTTPException) as error:
            submit_source_job(
                connection, principal, repository_id
            )

        assert error.value.status_code == 403


def test_expired_credential(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        connection.execute(
            update(credentials)
            .where(credentials.c.id == principal.credential_id)
            .values(
                created_at=utcnow() - timedelta(days=2),
                expires_at=utcnow() - timedelta(days=1),
            )
        )

        with pytest.raises(HTTPException) as error:
            submit_source_job(
                connection, principal, repository_id
            )

        assert error.value.status_code == 403


def test_wrong_owner(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        with pytest.raises(HTTPException) as error:
            validate_job_credential(
                connection,
                uuid4(),
                principal.credential_id,
                repository_id,
            )

        assert error.value.status_code == 403


def test_archived_repository(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        connection.execute(
            update(repositories)
            .where(repositories.c.id == repository_id)
            .values(status="archived")
        )

        with pytest.raises(HTTPException) as error:
            submit_source_job(
                connection, principal, repository_id
            )

        assert error.value.status_code == 409


def test_non_owner_credential(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        record, _ = issue_credential(
            connection,
            principal.owner_id,
            "Read Credential",
            ["read"],
        )

        reader = Principal(
            principal.owner_id,
            record["id"],
            None,
            frozenset(["read"]),
        )

        with pytest.raises(HTTPException) as error:
            submit_source_job(
                connection, reader, repository_id
            )

        assert error.value.status_code == 403


def test_public_response_hides_internal_fields(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        job, _ = submit_source_job(
            connection, principal, repository_id
        )

        response = public_job_view(job)

        assert "credential_id" not in response
        assert "owner_id" not in response
        assert "lease_token" not in response
        assert "lease_expires_at" not in response
        assert "result" not in response
        assert response["id"] == str(job["id"])
