from datetime import timedelta
from uuid import UUID

from sqlalchemy import select, update

from backend.app.continuous.auth import utcnow
from backend.app.continuous.tables import credentials


def headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register(
    client, token: str, url: str = "https://github.com/example/project"
) -> dict:
    response = client.post(
        "/api/v1/repositories", headers=headers(token), json={"url": url}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_repository_ownership_and_default_mode(live):
    client, _, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    assert repository["mode"] == "shadow"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=headers(tokens[1])).status_code == 404
    assert (
        client.patch(
            path, headers=headers(tokens[1]), json={"status": "archived"}
        ).status_code
        == 404
    )
    assert (
        client.get("/api/v1/repositories", headers=headers(tokens[1])).json()["items"]
        == []
    )
    assert (
        len(
            client.get("/api/v1/repositories", headers=headers(tokens[0])).json()[
                "items"
            ]
        )
        == 1
    )
    assert (
        client.post(
            "/api/v1/repositories",
            headers=headers(tokens[0]),
            json={"url": repository["url"]},
        ).status_code
        == 409
    )
    assert register(client, tokens[1])["id"] != repository["id"]


def test_documentation_approvals_require_repository_owner(live):
    client, _, tokens = live
    owner = headers(tokens[0])
    repo = register(client, tokens[0])
    path = f"/api/v1/repositories/{repo['id']}"
    approved = {"policy": {"approved_documentation_paths": ["docs/guide.md"]}}
    assert (
        client.patch(
            path, headers=owner, json={"policy": {"mandatory_test_ids": ["test_core"]}}
        ).status_code
        == 200
    )
    reader = client.post(
        path + "/integrations", headers=owner, json={"name": "CI"}
    ).json()
    assert (
        client.patch(path, headers=headers(reader["token"]), json=approved).status_code
        == 403
    )
    assert (
        client.patch(path, headers=headers(tokens[1]), json=approved).status_code == 404
    )
    assert client.patch(path, headers=owner, json=approved).status_code == 200
    record = client.get(path, headers=headers(reader["token"])).json()
    assert record["policy"]["approved_documentation_paths"] == ["docs/guide.md"]
    assert record["policy"]["mandatory_test_ids"] == ["test_core"]


def test_scoped_tokens_are_hashed_revocable_and_repository_bound(live):
    client, engine, tokens = live
    first = register(client, tokens[0])
    second = register(client, tokens[0], "https://github.com/example/second")
    path = f"/api/v1/repositories/{first['id']}"
    issued = client.post(
        path + "/integrations",
        headers=headers(tokens[0]),
        json={"name": "CI", "scopes": ["read"]},
    )
    assert issued.status_code == 201
    credential = issued.json()
    ci_headers = headers(credential["token"])
    assert client.get(path, headers=ci_headers).status_code == 200
    assert (
        client.get(
            f"/api/v1/repositories/{second['id']}", headers=ci_headers
        ).status_code
        == 404
    )
    assert (
        client.patch(path, headers=ci_headers, json={"mode": "full"}).status_code == 403
    )
    assert (
        client.post(
            path + "/integrations", headers=ci_headers, json={"name": "escalation"}
        ).status_code
        == 403
    )
    listed = client.get(path + "/integrations", headers=headers(tokens[0]))
    assert "token" not in listed.json()[0]
    assert "token_hash" not in listed.text
    with engine.connect() as connection:
        stored = (
            connection.execute(
                select(credentials).where(credentials.c.id == UUID(credential["id"]))
            )
            .mappings()
            .one()
        )
    assert len(stored["token_hash"]) == 64
    assert credential["token"] not in str(dict(stored))
    assert (
        client.delete(
            path + "/integrations/" + credential["id"], headers=headers(tokens[1])
        ).status_code
        == 404
    )
    assert (
        client.delete(
            path + "/integrations/" + credential["id"], headers=headers(tokens[0])
        ).status_code
        == 204
    )
    assert client.get(path, headers=ci_headers).status_code == 401


def test_expired_and_tampered_tokens_fail(live):
    client, engine, tokens = live
    token = tokens[0]
    assert (
        client.get("/api/v1/repositories", headers=headers(token + "x")).status_code
        == 401
    )
    assert (
        client.get("/api/v1/repositories", headers=headers("qc_invalid")).status_code
        == 401
    )
    with engine.begin() as connection:
        connection.execute(
            update(credentials)
            .where(credentials.c.id == UUID(token[3:].split(".")[0]))
            .values(
                created_at=utcnow() - timedelta(days=2),
                expires_at=utcnow() - timedelta(days=1),
            )
        )
    assert client.get("/api/v1/repositories", headers=headers(token)).status_code == 401


def test_archive_revokes_integrations_and_preserves_repository(live):
    client, _, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    token = client.post(
        path + "/integrations", headers=headers(tokens[0]), json={"name": "CI"}
    ).json()["token"]
    assert (
        client.patch(
            path, headers=headers(tokens[0]), json={"status": "archived"}
        ).status_code
        == 200
    )
    assert client.get(path, headers=headers(token)).status_code == 401
    assert client.get(path, headers=headers(tokens[0])).json()["status"] == "archived"
    assert (
        client.post(
            path + "/integrations", headers=headers(tokens[0]), json={"name": "CI"}
        ).status_code
        == 409
    )


def test_registration_rejects_unsafe_metadata(live):
    client, _, tokens = live
    for url in (
        "http://github.com/a/b",
        "https://localhost/a/b",
        "https://user:secret@github.com/a/b",
        "https://github.com/a/b?token=x",
    ):
        response = client.post(
            "/api/v1/repositories", headers=headers(tokens[0]), json={"url": url}
        )
        assert response.status_code == 422
    assert (
        client.get(
            "/api/v1/repositories?limit=10000", headers=headers(tokens[0])
        ).status_code
        == 422
    )
