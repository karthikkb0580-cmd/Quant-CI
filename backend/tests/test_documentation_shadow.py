from copy import deepcopy
from uuid import UUID

import pytest

from scripts.validation import documentation_shadow as shadow

BASE = "a" * 40
HEAD = "b" * 40
REPOSITORY_ID = str(UUID(int=1))


@pytest.fixture
def event():
    return {
        "repository": {
            "id": 42,
            "full_name": "example/project",
            "default_branch": "main",
        },
        "ref": "refs/heads/main",
        "before": BASE,
        "after": HEAD,
        "forced": False,
        "created": False,
        "deleted": False,
    }


@pytest.fixture
def environment():
    return {
        "GITHUB_EVENT_NAME": "push",
        "GITHUB_REPOSITORY_ID": "42",
        "GITHUB_REPOSITORY": "example/project",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_SHA": HEAD,
    }


@pytest.fixture
def record():
    return {
        "id": REPOSITORY_ID,
        "provider": "github",
        "status": "active",
        "external_id": "42",
        "repository_owner": "example",
        "name": "project",
        "policy": {
            "approved_documentation_paths": ["README.md"],
        },
    }


def test_valid_push_identity(event, environment):
    identity = shadow.validate_event(event, environment)

    assert identity["base_sha"] == BASE
    assert identity["head_sha"] == HEAD
    assert identity["github_repository_id"] == "42"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("forced", True),
        ("created", True),
        ("deleted", True),
        ("ref", "refs/heads/feature"),
        ("before", "0" * 40),
        ("after", "c" * 40),
        ("before", "invalid"),
    ],
)
def test_unsupported_events_fail_closed(
    event,
    environment,
    field,
    value,
):
    event[field] = value

    with pytest.raises(ValueError):
        shadow.validate_event(event, environment)


def test_pull_request_cannot_access_policy(
    event,
    environment,
    monkeypatch,
):
    environment["GITHUB_EVENT_NAME"] = "pull_request"

    def forbidden(*args, **kwargs):
        raise AssertionError("Policy must not be requested")

    monkeypatch.setattr(shadow, "fetch_policy", forbidden)

    result = shadow.policy_envelope(event, environment)

    assert result["policy"] is None


def test_repository_identity_mismatch(event, environment):
    environment["GITHUB_REPOSITORY_ID"] = "99"

    with pytest.raises(ValueError):
        shadow.validate_event(event, environment)


def test_valid_repository_policy(event, environment, record):
    identity = shadow.validate_event(event, environment)

    policy = shadow.policy_from_record(
        record,
        identity,
        REPOSITORY_ID,
    )

    assert policy["paths"] == ["README.md"]
    assert policy["github_repository_id"] == "42"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", str(UUID(int=2))),
        ("status", "archived"),
        ("external_id", "99"),
        ("provider", "unknown"),
        ("repository_owner", "other"),
        ("name", "other"),
    ],
)
def test_untrusted_repository_policy(
    event,
    environment,
    record,
    field,
    value,
):
    identity = shadow.validate_event(event, environment)

    record[field] = value

    with pytest.raises(ValueError):
        shadow.policy_from_record(
            record,
            identity,
            REPOSITORY_ID,
        )


@pytest.mark.parametrize(
    "origin",
    [
        "http://example.invalid",
        "https://user:password@example.invalid",
        "https://example.invalid/api",
        "https://example.invalid?token=value",
        "https://example.invalid#fragment",
        "",
    ],
)
def test_invalid_api_origin(origin):
    with pytest.raises(ValueError):
        shadow.validate_api_origin(origin)


def test_valid_api_origin():
    assert (
        shadow.validate_api_origin("https://example.invalid/")
        == "https://example.invalid"
    )


def test_missing_policy_preserves_full_execution(
    tmp_path,
    event,
    environment,
):
    report = shadow.analyze_shadow(
        tmp_path,
        event,
        environment,
        {},
    )

    assert report["state"] == "unknown"
    assert report["full_suite_required"] is True
    assert report["execution_authorized"] is False
    assert report["observed_compute_savings_seconds"] is None


def test_policy_replay_is_rejected(
    tmp_path,
    event,
    environment,
    record,
):
    identity = shadow.validate_event(event, environment)

    policy = shadow.policy_from_record(
        record,
        identity,
        REPOSITORY_ID,
    )

    replay = deepcopy(identity)
    replay["head_sha"] = "c" * 40

    report = shadow.analyze_shadow(
        tmp_path,
        event,
        environment,
        {
            "version": shadow.VERSION,
            "identity": replay,
            "policy": policy,
            "reason": None,
        },
    )

    assert report["state"] == "unknown"
    assert report["full_suite_required"] is True


def test_checkout_mismatch(
    tmp_path,
    event,
    environment,
    record,
    monkeypatch,
):
    identity = shadow.validate_event(event, environment)

    policy = shadow.policy_from_record(
        record,
        identity,
        REPOSITORY_ID,
    )

    monkeypatch.setattr(
        "backend.app.intelligence.commit_diff.run_git",
        lambda *args: ("c" * 40).encode(),
    )

    report = shadow.analyze_shadow(
        tmp_path,
        event,
        environment,
        {
            "version": shadow.VERSION,
            "identity": identity,
            "policy": policy,
            "reason": None,
        },
    )

    assert report["state"] == "unknown"
    assert report["execution_authorized"] is False


def test_git_environment_removes_credentials(monkeypatch):
    monkeypatch.setenv("QUANTCI_API_TOKEN", "test")
    monkeypatch.setenv("GH_TOKEN", "test")
    monkeypatch.setenv("GITHUB_TOKEN", "test")
    monkeypatch.setenv("GIT_EXTERNAL_DIFF", "test")

    monkeypatch.setattr(
        shadow.os,
        "environ",
        dict(shadow.os.environ),
    )

    shadow.sanitize_git_environment()

    assert "QUANTCI_API_TOKEN" not in shadow.os.environ
    assert "GH_TOKEN" not in shadow.os.environ
    assert "GITHUB_TOKEN" not in shadow.os.environ
    assert "GIT_EXTERNAL_DIFF" not in shadow.os.environ
    assert shadow.os.environ["GIT_TERMINAL_PROMPT"] == "0"
