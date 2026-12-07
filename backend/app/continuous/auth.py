import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update
from sqlalchemy.engine import Connection, Engine

from backend.app.continuous.tables import credentials, repositories
from backend.app.database import database_url, postgres_engine

bearer = HTTPBearer(auto_error=False)


def utcnow() -> datetime:
    return datetime.now(UTC)


def live_engine(request: Request) -> Engine:
    override = getattr(request.app.state, "live_engine", None)
    if override is not None:
        return override
    url = database_url()
    if not url:
        raise HTTPException(503, "Repository storage requires PostgreSQL")
    return postgres_engine(url)


def issue_credential(
    connection: Connection,
    owner_id: UUID,
    name: str,
    scopes: list[str],
    days: int = 90,
    repository_id: UUID | None = None,
) -> tuple[dict, str]:
    identifier = uuid4()
    token = f"qc_{identifier.hex}.{secrets.token_urlsafe(32)}"
    now = utcnow()
    record = {
        "id": identifier,
        "owner_id": owner_id,
        "repository_id": repository_id,
        "name": name,
        "scopes": scopes,
        "created_at": now,
        "expires_at": now + timedelta(days=days),
        "revoked_at": None,
        "last_used_at": None,
    }
    connection.execute(
        credentials.insert().values(
            **record, token_hash=hashlib.sha256(token.encode()).hexdigest()
        )
    )
    return record, token


@dataclass(frozen=True)
class Principal:
    owner_id: UUID
    credential_id: UUID
    repository_id: UUID | None
    scopes: frozenset[str]

    def require_owner(self) -> None:
        if self.repository_id is not None or "owner" not in self.scopes:
            raise HTTPException(403, "An owner credential is required")


def browser_origin() -> str:
    origin = os.getenv("QUANTCI_PUBLIC_ORIGIN", "").strip()
    parsed = urlsplit(origin)

    production = os.getenv("QUANTCI_ENV") == "production"

    valid_scheme = parsed.scheme == "https" or (
        not production
        and parsed.scheme == "http"
        and parsed.hostname in {"localhost", "127.0.0.1"}
    )

    if (
        not valid_scheme
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise HTTPException(503, "Browser authentication is not configured")

    return origin


def browser_cookie_name() -> str:
    origin = os.getenv("QUANTCI_PUBLIC_ORIGIN", "")

    if origin.startswith("https://"):
        return "__Host-quantci_session"

    return "quantci_session"


def require_browser_origin(request: Request) -> None:
    if request.headers.get("origin") != browser_origin():
        raise HTTPException(403, "Untrusted request origin")


def authenticate(
    request: Request,
    authorization: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer),
    ],
) -> Principal:
    failure = HTTPException(
        401,
        "Invalid or expired credential",
        headers={"WWW-Authenticate": "Bearer"},
    )

    browser_session = False

    if authorization is not None:
        if authorization.scheme.lower() != "bearer":
            raise failure

        token = authorization.credentials
    else:
        if request.headers.get("authorization"):
            raise failure

        token = request.cookies.get(browser_cookie_name(), "")
        browser_session = True

        if token and request.method not in {"GET", "HEAD", "OPTIONS"}:
            require_browser_origin(request)

    if len(token) > 150 or not token.startswith("qc_") or "." not in token:
        raise failure

    try:
        identifier = UUID(hex=token[3:].split(".", 1)[0])
    except ValueError:
        raise failure from None

    now = utcnow()

    with live_engine(request).begin() as connection:
        record = (
            connection.execute(
                select(credentials).where(credentials.c.id == identifier)
            )
            .mappings()
            .first()
        )

        expected = record["token_hash"] if record else "0" * 64

        valid = hmac.compare_digest(
            expected,
            hashlib.sha256(token.encode()).hexdigest(),
        )

        if (
            not valid
            or record is None
            or record["revoked_at"]
            or record["expires_at"] <= now
        ):
            raise failure

        scopes = frozenset(record["scopes"])

        if browser_session:
            if (
                "browser_session" not in scopes
                or "owner" not in scopes
                or record["repository_id"] is not None
            ):
                raise failure
        elif "browser_session" in scopes:
            raise failure

        connection.execute(
            update(credentials)
            .where(credentials.c.id == identifier)
            .values(last_used_at=now)
        )

        return Principal(
            record["owner_id"],
            identifier,
            record["repository_id"],
            scopes,
        )


def repository_access(
    connection: Connection,
    principal: Principal,
    repository_id: UUID,
    scope: str = "read",
    lock: bool = False,
) -> dict:
    if principal.repository_id is not None and principal.repository_id != repository_id:
        raise HTTPException(404, "Repository not found")
    if "owner" not in principal.scopes and scope not in principal.scopes:
        raise HTTPException(403, "Credential scope does not allow this action")
    query = select(repositories).where(
        repositories.c.id == repository_id,
        repositories.c.owner_id == principal.owner_id,
    )
    if lock:
        query = query.with_for_update()
    record = connection.execute(query).mappings().first()
    if record is None:
        raise HTTPException(404, "Repository not found")
    if record["status"] != "active" and principal.repository_id is not None:
        raise HTTPException(403, "Repository is archived")
    return dict(record)
