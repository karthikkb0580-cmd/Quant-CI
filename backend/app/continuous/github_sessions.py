import os
import threading
import time
from collections import OrderedDict
from uuid import UUID

from fastapi import HTTPException

_lock = threading.Lock()
_sessions = OrderedDict()
MAX_SESSIONS = 1000
MAX_LIFETIME = 28800


def github_app_enabled():
    return os.getenv("QUANTCI_GITHUB_APP_ENABLED", "").lower() == "true"


def store_github_session(session_token, github_token, expires_in):
    session_id = UUID(hex=session_token[3:].split(".", 1)[0])
    lifetime = min(int(expires_in), MAX_LIFETIME)
    now = time.monotonic()

    if lifetime <= 0:
        raise ValueError("Invalid GitHub token expiration")

    with _lock:
        for key, (_, expiry) in list(_sessions.items()):
            if expiry <= now:
                _sessions.pop(key, None)

        _sessions[session_id] = (
            github_token,
            now + lifetime,
        )

        _sessions.move_to_end(session_id)

        while len(_sessions) > MAX_SESSIONS:
            _sessions.popitem(last=False)


def remove_github_session(session_id):
    with _lock:
        _sessions.pop(session_id, None)


def github_access_token(user, supplied=None):
    if supplied is not None:
        return supplied.get_secret_value()

    if not github_app_enabled():
        return None

    if "browser_session" not in user.scopes:
        return None

    with _lock:
        record = _sessions.get(user.credential_id)

        if record:
            token, expiry = record

            if expiry > time.monotonic():
                _sessions.move_to_end(user.credential_id)
                return token

            _sessions.pop(user.credential_id, None)

    raise HTTPException(
        401,
        "GitHub repository authorization expired. Sign out and reconnect with GitHub.",
    )
