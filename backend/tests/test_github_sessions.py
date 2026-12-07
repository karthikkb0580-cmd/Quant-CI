from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from backend.app.continuous.github_sessions import (
    github_access_token,
    remove_github_session,
    store_github_session,
)


def principal(identifier):
    return SimpleNamespace(
        credential_id=identifier,
        scopes=frozenset({"owner", "browser_session"}),
    )


def test_independent_github_sessions(monkeypatch):
    monkeypatch.setenv("QUANTCI_GITHUB_APP_ENABLED", "true")

    first = uuid4()
    second = uuid4()

    try:
        store_github_session(f"qc_{first.hex}.secret", "ghu_first", 3600)
        store_github_session(f"qc_{second.hex}.secret", "ghu_second", 3600)

        assert github_access_token(principal(first)) == "ghu_first"
        assert github_access_token(principal(second)) == "ghu_second"
    finally:
        remove_github_session(first)
        remove_github_session(second)


def test_missing_session_requires_authorization(monkeypatch):
    monkeypatch.setenv("QUANTCI_GITHUB_APP_ENABLED", "true")

    with pytest.raises(HTTPException) as error:
        github_access_token(principal(uuid4()))

    assert error.value.status_code == 401


def test_manual_pat_fallback(monkeypatch):
    monkeypatch.setenv("QUANTCI_GITHUB_APP_ENABLED", "true")

    assert (
        github_access_token(
            principal(uuid4()),
            SecretStr("temporary-token"),
        )
        == "temporary-token"
    )


def test_disabled_github_app_preserves_existing_behavior(monkeypatch):
    monkeypatch.setenv("QUANTCI_GITHUB_APP_ENABLED", "false")

    assert github_access_token(principal(uuid4())) is None


def test_logout_removes_github_authorization(monkeypatch):
    monkeypatch.setenv("QUANTCI_GITHUB_APP_ENABLED", "true")

    identifier = uuid4()

    store_github_session(f"qc_{identifier.hex}.secret", "ghu_demo", 3600)

    remove_github_session(identifier)

    with pytest.raises(HTTPException) as error:
        github_access_token(principal(identifier))

    assert error.value.status_code == 401
