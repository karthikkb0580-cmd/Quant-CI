from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.app.api import oauth
from backend.app.continuous.github_sessions import (
    github_access_token,
    remove_github_session,
)


def configure(monkeypatch):
    monkeypatch.setenv(
        "QUANTCI_PUBLIC_ORIGIN",
        "https://quantci.example.com",
    )
    monkeypatch.setenv(
        "QUANTCI_GITHUB_APP_ENABLED",
        "true",
    )
    monkeypatch.setenv(
        "GITHUB_APP_CLIENT_ID",
        "test-app-client",
    )
    monkeypatch.setenv(
        "GITHUB_APP_CLIENT_SECRET",
        "test-app-secret",
    )


def test_github_app_configuration(monkeypatch):
    configure(monkeypatch)

    client_id, client_secret, callback = oauth.oauth_config()

    assert client_id == "test-app-client"
    assert client_secret == "test-app-secret"
    assert callback.endswith("/api/v1/auth/github/callback")


def test_existing_oauth_configuration(monkeypatch):
    configure(monkeypatch)

    monkeypatch.setenv("QUANTCI_GITHUB_APP_ENABLED", "false")
    monkeypatch.setenv("GITHUB_OAUTH_CLIENT_ID", "legacy-client")
    monkeypatch.setenv("GITHUB_OAUTH_CLIENT_SECRET", "legacy-secret")

    client_id, client_secret, _ = oauth.oauth_config()

    assert client_id == "legacy-client"
    assert client_secret == "legacy-secret"


def test_github_app_user_identity(monkeypatch):
    configure(monkeypatch)

    responses = iter(
        [
            {
                "access_token": "ghu_test_token",
                "expires_in": 28800,
            },
            {
                "id": 12345,
                "login": "test-user",
            },
        ]
    )

    monkeypatch.setattr(
        oauth,
        "github_json",
        lambda *args, **kwargs: next(responses),
    )

    result = oauth.get_github_identity("test-code", "test-verifier")

    assert result == (
        12345,
        "test-user",
        "ghu_test_token",
        28800,
    )


def test_non_expiring_app_token_rejected(monkeypatch):
    configure(monkeypatch)

    responses = iter(
        [
            {"access_token": "ghu_test_token"},
            {"id": 12345, "login": "test-user"},
        ]
    )

    monkeypatch.setattr(
        oauth,
        "github_json",
        lambda *args, **kwargs: next(responses),
    )

    with pytest.raises(ValueError):
        oauth.get_github_identity("test-code", "test-verifier")


def test_callback_stores_user_token(monkeypatch):
    configure(monkeypatch)

    identifier = uuid4()
    session_token = f"qc_{identifier.hex}.secret"
    state = "a" * 43
    verifier = "b" * 64

    request = SimpleNamespace(
        cookies={oauth.state_cookie_name(): f"{state}.{verifier}"}
    )

    monkeypatch.setattr(
        oauth,
        "get_github_identity",
        lambda code, verifier: (
            12345,
            "test-user",
            "ghu_authorized_user",
            3600,
        ),
    )

    monkeypatch.setattr(
        oauth,
        "create_browser_session",
        lambda *args: session_token,
    )

    principal = SimpleNamespace(
        credential_id=identifier,
        scopes=frozenset({"owner", "browser_session"}),
    )

    try:
        response = oauth.github_callback(
            request,
            code="valid-code",
            state=state,
        )

        assert response.status_code == 303

        assert github_access_token(principal) == "ghu_authorized_user"

    finally:
        remove_github_session(identifier)
