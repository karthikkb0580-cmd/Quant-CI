import base64
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
from urllib.parse import urlencode
from urllib.request import (
    HTTPRedirectHandler,
    build_opener,
)
from urllib.request import (
    Request as URLRequest,
)
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import select, text, update

from backend.app.continuous.auth import (
    authenticate,
    browser_cookie_name,
    browser_origin,
    issue_credential,
    live_engine,
    require_browser_origin,
    utcnow,
)
from backend.app.continuous.github_sessions import (
    github_app_enabled,
    remove_github_session,
    store_github_session,
)
from backend.app.continuous.tables import (
    credentials,
    github_identities,
    owners,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)

STATE_LIFETIME = 600
SESSION_LIFETIME = 86400


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def oauth_config():
    origin = browser_origin()
    if github_app_enabled():
        client_id = os.getenv("GITHUB_APP_CLIENT_ID", "").strip()
        client_secret = os.getenv("GITHUB_APP_CLIENT_SECRET", "").strip()
    else:
        client_id = os.getenv("GITHUB_OAUTH_CLIENT_ID", "").strip()
        client_secret = os.getenv("GITHUB_OAUTH_CLIENT_SECRET", "").strip()

    if not client_id or not client_secret:
        raise HTTPException(503, "GitHub login is not configured")

    return (
        client_id,
        client_secret,
        f"{origin}/api/v1/auth/github/callback",
    )


def state_cookie_name():
    if browser_origin().startswith("https://"):
        return "__Host-quantci_oauth"

    return "quantci_oauth"


def set_secure_cookie(response, name, value, lifetime):
    response.set_cookie(
        key=name,
        value=value,
        max_age=lifetime,
        httponly=True,
        secure=browser_origin().startswith("https://"),
        samesite="lax",
        path="/",
    )


def clear_secure_cookie(response, name):
    response.delete_cookie(
        key=name,
        path="/",
        httponly=True,
        secure=browser_origin().startswith("https://"),
        samesite="lax",
    )


def pkce_challenge(verifier):
    return (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )


def github_json(url, headers, data=None):
    request = URLRequest(
        url,
        headers=headers,
        data=data,
    )

    with build_opener(NoRedirect()).open(
        request,
        timeout=15,
    ) as response:
        content = response.read(1_000_001)

    if len(content) > 1_000_000:
        raise ValueError("GitHub response exceeds size limit")

    result = json.loads(content)

    if not isinstance(result, dict):
        raise TypeError("Invalid GitHub response")

    return result


def get_github_identity(code, verifier):
    client_id, client_secret, redirect_uri = oauth_config()

    token_response = github_json(
        "https://github.com/login/oauth/access_token",
        {
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "QuantCI",
        },
        urlencode(
            {
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
                "code_verifier": verifier,
            }
        ).encode(),
    )

    access_token = token_response.get("access_token")

    if not isinstance(access_token, str) or not access_token:
        logger.warning("GitHub token exchange rejected")
        raise ValueError("GitHub authorization failed")

    if len(access_token) > 500:
        raise ValueError("Invalid GitHub access token")

    profile = github_json(
        "https://api.github.com/user",
        {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "QuantCI",
        },
    )

    github_id = profile.get("id")
    github_login = profile.get("login")

    if (
        type(github_id) is not int
        or not 0 < github_id < 2**63
        or not isinstance(github_login, str)
        or not 1 <= len(github_login) <= 100
    ):
        raise ValueError("Invalid GitHub identity")

    if github_app_enabled():
        expires_in = token_response.get("expires_in")

        if (
            not access_token.startswith("ghu_")
            or type(expires_in) is not int
            or expires_in <= 0
        ):
            logger.warning("Invalid or non-expiring GitHub App authorization")
            raise ValueError("Invalid GitHub App user token")

        return github_id, github_login, access_token, expires_in

    return github_id, github_login


def create_browser_session(request, github_id, github_login):
    now = utcnow()

    with live_engine(request).begin() as connection:
        connection.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": -github_id},
        )

        identity = (
            connection.execute(
                select(github_identities).where(
                    github_identities.c.github_user_id == github_id
                )
            )
            .mappings()
            .first()
        )

        if identity is None:
            owner_id = uuid4()

            connection.execute(
                owners.insert().values(
                    id=owner_id,
                    name=github_login,
                    created_at=now,
                )
            )

            connection.execute(
                github_identities.insert().values(
                    github_user_id=github_id,
                    owner_id=owner_id,
                    github_login=github_login,
                    created_at=now,
                    updated_at=now,
                )
            )
        else:
            owner_id = identity["owner_id"]

            connection.execute(
                update(github_identities)
                .where(github_identities.c.github_user_id == github_id)
                .values(
                    github_login=github_login,
                    updated_at=now,
                )
            )

        _, token = issue_credential(
            connection,
            owner_id,
            "GitHub browser session",
            ["owner", "browser_session"],
            days=1,
        )

    return token


def failed_login():
    response = RedirectResponse(
        url=f"{browser_origin()}/app/repositories?auth=error",
        status_code=303,
    )

    clear_secure_cookie(response, state_cookie_name())

    return response


@router.get("/status")
def authentication_status():
    try:
        oauth_config()
    except HTTPException:
        return {"github_enabled": False}
    return {"github_enabled": True}


@router.get("/session")
def session_status(request: Request):
    try:
        authenticate(request, None)
    except HTTPException as failure:
        if failure.status_code != 401:
            raise
        return {"authenticated": False}
    return {"authenticated": True}


@router.get("/github")
def github_login():
    client_id, _, redirect_uri = oauth_config()

    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)

    authorization_url = "https://github.com/login/oauth/authorize?" + urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            **({} if github_app_enabled() else {"scope": ""}),
            "state": state,
            "code_challenge": pkce_challenge(verifier),
            "code_challenge_method": "S256",
        }
    )

    response = RedirectResponse(
        url=authorization_url,
        status_code=302,
    )

    set_secure_cookie(
        response,
        state_cookie_name(),
        f"{state}.{verifier}",
        STATE_LIFETIME,
    )

    return response


@router.get("/github/callback")
def github_callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
):
    stored = request.cookies.get(state_cookie_name(), "")

    expected_state, separator, verifier = stored.partition(".")

    if (
        error
        or not code
        or len(code) > 512
        or not separator
        or not re.fullmatch(r"[A-Za-z0-9_-]{43}", state)
        or not re.fullmatch(r"[A-Za-z0-9_-]{43}", expected_state)
        or not re.fullmatch(r"[A-Za-z0-9_-]{43,128}", verifier)
        or not hmac.compare_digest(state, expected_state)
    ):
        return failed_login()

    try:
        identity = get_github_identity(code, verifier)
        github_id, github_login = identity[:2]
    except (OSError, ValueError, TypeError) as failure:
        logger.warning(
            "GitHub authentication failed: %s",
            type(failure).__name__,
        )
        return failed_login()

    token = create_browser_session(
        request,
        github_id,
        github_login,
    )

    if github_app_enabled():
        store_github_session(
            token,
            identity[2],
            identity[3],
        )

    response = RedirectResponse(
        url=f"{browser_origin()}/app/repositories",
        status_code=303,
    )

    clear_secure_cookie(response, state_cookie_name())

    set_secure_cookie(
        response,
        browser_cookie_name(),
        token,
        SESSION_LIFETIME,
    )

    return response


@router.post("/logout", status_code=204)
def logout(request: Request):
    require_browser_origin(request)

    if request.cookies.get(browser_cookie_name()):
        try:
            principal = authenticate(request, None)
        except HTTPException as exc:
            if exc.status_code != 401:
                raise
        else:
            if "browser_session" not in principal.scopes:
                raise HTTPException(403, "Invalid browser session")

            remove_github_session(principal.credential_id)

            with live_engine(request).begin() as connection:
                connection.execute(
                    update(credentials)
                    .where(credentials.c.id == principal.credential_id)
                    .values(revoked_at=utcnow())
                )

    response = Response(status_code=204)

    clear_secure_cookie(response, browser_cookie_name())

    return response
