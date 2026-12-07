from backend.tests.test_collections import GitHubFixture
from backend.tests.test_repository_ownership import headers, register


def test_automatic_collection_token_forwarding(live, monkeypatch):
    client, _engine, tokens = live

    received = []

    class AuthorizedGitHub(GitHubFixture):
        def __init__(self, token=None):
            super().__init__(token)
            received.append(token)

    monkeypatch.setattr(
        "integrations.python_collector.collector.GitHubClient",
        AuthorizedGitHub,
    )

    monkeypatch.setattr(
        "backend.app.api.collections.github_access_token",
        lambda user, supplied=None: "ghu_test_authorization",
    )

    repository = register(client, tokens[0])

    path = f"/api/v1/repositories/{repository['id']}"

    response = client.post(
        path + "/collections",
        json={},
        headers=headers(tokens[0]),
    )

    assert response.status_code == 202

    job_id = response.json()["id"]

    job = client.get(
        path + "/collections/" + job_id,
        headers=headers(tokens[0]),
    ).json()

    assert received == ["ghu_test_authorization"]
    assert job["status"] == "completed"
    assert job["summary"]["report_observations"] == 2

    assert "ghu_test_authorization" not in response.text


def test_resume_uses_resolved_token(live, monkeypatch):
    client, _engine, tokens = live

    received = []

    class AuthorizedGitHub(GitHubFixture):
        def __init__(self, token=None):
            super().__init__(token)
            received.append(token)

    monkeypatch.setattr(
        "integrations.python_collector.collector.GitHubClient",
        AuthorizedGitHub,
    )

    monkeypatch.setattr(
        "backend.app.api.collections.github_access_token",
        lambda user, supplied=None: "ghu_test_authorization",
    )

    repository = register(client, tokens[0])

    path = f"/api/v1/repositories/{repository['id']}"

    response = client.post(
        path + "/collections",
        json={},
        headers=headers(tokens[0]),
    )

    assert response.status_code == 202

    job_id = response.json()["id"]

    response = client.post(
        path + f"/collections/{job_id}/resume",
        json={},
        headers=headers(tokens[0]),
    )

    assert response.status_code == 202

    assert received == [
        "ghu_test_authorization",
        "ghu_test_authorization",
    ]
