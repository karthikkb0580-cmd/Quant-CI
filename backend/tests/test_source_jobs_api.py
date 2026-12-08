from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.continuous.auth import issue_credential
from backend.app.core.config import Settings
from backend.app.main import create_app


@pytest.fixture
def source_api(postgres, identity):
    principal, repository_id = identity

    with postgres.begin() as connection:
        _, token = issue_credential(
            connection,
            principal.owner_id,
            "Source API Test",
            ["owner"],
        )

    application = create_app(Settings(environment="test"))
    application.state.live_engine = postgres

    with TestClient(application) as client:
        yield (
            client,
            {"Authorization": f"Bearer {token}"},
            f"/api/v1/repositories/{repository_id}/source-jobs",
        )


def test_submit_source_job(source_api):
    client, headers, url = source_api

    response = client.post(url, headers=headers)

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "queued"
    assert data["created"]
    assert data["attempts"] == 0


def test_duplicate_source_job(source_api):
    client, headers, url = source_api

    first = client.post(url, headers=headers)
    second = client.post(url, headers=headers)

    assert first.status_code == 202
    assert second.status_code == 202
    assert first.json()["id"] == second.json()["id"]
    assert not second.json()["created"]


def test_source_job_status(source_api):
    client, headers, url = source_api

    created = client.post(url, headers=headers).json()

    response = client.get(
        f"{url}/{created['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_source_job_history(source_api):
    client, headers, url = source_api

    client.post(url, headers=headers)

    response = client.get(url, headers=headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_cancel_source_job(source_api):
    client, headers, url = source_api

    job = client.post(url, headers=headers).json()

    response = client.post(
        f"{url}/{job['id']}/cancel",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_source_job_requires_authentication(source_api):
    client, _, url = source_api

    response = client.post(url)

    assert response.status_code == 401


def test_unknown_source_job(source_api):
    client, headers, url = source_api

    response = client.get(
        f"{url}/{uuid4()}",
        headers=headers,
    )

    assert response.status_code == 404


def test_unknown_job_cancellation(source_api):
    client, headers, url = source_api

    response = client.post(
        f"{url}/{uuid4()}/cancel",
        headers=headers,
    )

    assert response.status_code == 404


def test_invalid_job_identifier(source_api):
    client, headers, url = source_api

    response = client.get(
        f"{url}/invalid-id",
        headers=headers,
    )

    assert response.status_code == 422


def test_invalid_pagination(source_api):
    client, headers, url = source_api

    response = client.get(
        f"{url}?limit=1000",
        headers=headers,
    )

    assert response.status_code == 422


def test_source_job_hides_internal_fields(source_api):
    client, headers, url = source_api

    response = client.post(url, headers=headers)

    assert response.status_code == 202

    data = response.json()

    for field in (
        "owner_id",
        "credential_id",
        "lease_token",
        "lease_expires_at",
        "result",
    ):
        assert field not in data


def test_source_job_pagination(source_api):
    client, headers, url = source_api

    for _ in range(3):
        job = client.post(url, headers=headers).json()

        response = client.post(
            f"{url}/{job['id']}/cancel",
            headers=headers,
        )

        assert response.status_code == 200

    first = client.get(
        f"{url}?limit=2",
        headers=headers,
    ).json()

    second = client.get(
        f"{url}?limit=2&offset=2",
        headers=headers,
    ).json()

    assert len(first["items"]) == 2
    assert first["has_more"]
    assert len(second["items"]) == 1
    assert not second["has_more"]
