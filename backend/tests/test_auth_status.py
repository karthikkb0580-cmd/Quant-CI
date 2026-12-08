from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app


def test_auth_status_without_configuration(monkeypatch):
    monkeypatch.delenv("QUANTCI_PUBLIC_ORIGIN", raising=False)
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.get("/api/v1/auth/status")
    assert response.status_code == 200
    assert response.json() == {"github_enabled": False}


def test_auth_status_never_exposes_secrets(monkeypatch):
    monkeypatch.setenv("QUANTCI_PUBLIC_ORIGIN", "http://127.0.0.1:4173")
    monkeypatch.setenv("QUANTCI_ENV", "test")
    monkeypatch.setenv("GITHUB_OAUTH_CLIENT_ID", "test-client")
    monkeypatch.setenv("GITHUB_OAUTH_CLIENT_SECRET", "private-value")
    monkeypatch.setenv("QUANTCI_GITHUB_APP_ENABLED", "false")
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.get("/api/v1/auth/status")
    assert response.json() == {"github_enabled": True}


def test_anonymous_session_is_a_normal_response():
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.get("/api/v1/auth/session")
    assert response.status_code == 200
    assert response.json() == {"authenticated": False}


def test_session_status_checks_browser_credential(live, monkeypatch):
    from sqlalchemy import select

    from backend.app.continuous.auth import issue_credential
    from backend.app.continuous.tables import owners

    monkeypatch.setenv("QUANTCI_PUBLIC_ORIGIN", "http://127.0.0.1:8000")
    client, engine, tokens = live
    with engine.begin() as connection:
        owner_id = connection.scalar(select(owners.c.id).limit(1))
        _, token = issue_credential(
            connection, owner_id, "Session check", ["owner", "browser_session"]
        )
    client.cookies.set("quantci_session", token)
    assert client.get("/api/v1/auth/session").json() == {"authenticated": True}
    client.cookies.set("quantci_session", tokens[0])
    assert client.get("/api/v1/auth/session").json() == {"authenticated": False}
