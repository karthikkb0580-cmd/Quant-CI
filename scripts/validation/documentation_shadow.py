import argparse
import json
import os
import re
import sys
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID

VERSION = "quantci-documentation-shadow-v1"
MAX_RESPONSE_BYTES = 2_000_000
SHA_PATTERN = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_event(event, env):
    if env.get("GITHUB_EVENT_NAME") != "push":
        raise ValueError("unsupported_event")

    repository = event["repository"]
    repository_id = repository["id"]
    name = repository["full_name"]
    branch = repository["default_branch"]

    if (
        type(repository_id) is not int
        or repository_id <= 0
        or str(repository_id) != env.get("GITHUB_REPOSITORY_ID")
        or name.casefold() != env.get("GITHUB_REPOSITORY", "").casefold()
    ):
        raise ValueError("repository_identity_mismatch")

    expected_ref = f"refs/heads/{branch}"

    if (
        event["ref"] != expected_ref
        or env.get("GITHUB_REF") != expected_ref
        or any(event.get(key) is not False for key in ("forced", "created", "deleted"))
    ):
        raise ValueError("unsupported_push_range")

    base = event["before"]
    head = event["after"]

    if (
        not isinstance(base, str)
        or not isinstance(head, str)
        or not SHA_PATTERN.fullmatch(base)
        or not SHA_PATTERN.fullmatch(head)
        or set(base) == {"0"}
        or set(head) == {"0"}
        or base == head
        or head != env.get("GITHUB_SHA")
    ):
        raise ValueError("invalid_commit_range")

    return {
        "repository": name,
        "github_repository_id": str(repository_id),
        "base_sha": base,
        "head_sha": head,
        "ref": expected_ref,
    }


def validate_api_origin(origin):
    parsed = urlsplit(origin)

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("invalid_api_origin")

    return origin.rstrip("/")


def policy_from_record(record, identity, repository_id):
    from backend.app.intelligence.documentation_preflight import parse_policy

    if (
        record["id"] != repository_id
        or record["provider"] != "github"
        or record["status"] != "active"
        or record["external_id"] != identity["github_repository_id"]
        or f"{record['repository_owner']}/{record['name']}".casefold()
        != identity["repository"].casefold()
    ):
        raise ValueError("repository_policy_identity_mismatch")

    policy = {
        "repository_id": repository_id,
        "github_repository_id": identity["github_repository_id"],
        "paths": record["policy"]["approved_documentation_paths"],
    }

    parse_policy(policy)

    return policy


def fetch_policy(identity, env):
    from backend.app.intelligence.unified_evidence import decode_evidence

    origin = validate_api_origin(env.get("QUANTCI_API_URL", ""))
    repository_id = env.get("QUANTCI_REPOSITORY_ID", "")
    token = env.get("QUANTCI_API_TOKEN", "")

    if str(UUID(repository_id)) != repository_id or not token:
        raise ValueError("missing_policy_credentials")

    request = Request(
        f"{origin}/api/v1/repositories/{repository_id}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
        method="GET",
    )

    with build_opener(NoRedirect).open(
        request,
        timeout=15,
    ) as response:
        raw = response.read(MAX_RESPONSE_BYTES + 1)

    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("policy_response_size_limit")

    record = decode_evidence(raw)

    return policy_from_record(record, identity, repository_id)


def policy_envelope(event, env):
    try:
        identity = validate_event(event, env)

        return {
            "version": VERSION,
            "identity": identity,
            "policy": fetch_policy(identity, env),
            "reason": None,
        }

    except ValueError, TypeError, KeyError, OSError, AttributeError:
        return {
            "version": VERSION,
            "identity": None,
            "policy": None,
            "reason": "trusted_policy_unavailable",
        }


def analyze_shadow(root, event, env, envelope):
    from backend.app.intelligence.commit_diff import run_git
    from backend.app.intelligence.documentation_preflight import (
        documentation_preflight,
        parse_policy,
    )

    started = perf_counter()

    report = {
        "version": VERSION,
        "identity": None,
        "state": "unknown",
        "reasons": [],
        "preflight": None,
        "execution_authorized": False,
        "full_suite_required": True,
        "observed_compute_savings_seconds": None,
    }

    try:
        identity = validate_event(event, env)
        report["identity"] = identity

        if (
            envelope["version"] != VERSION
            or envelope["identity"] != identity
            or envelope["reason"] is not None
        ):
            raise ValueError("policy_envelope_identity_mismatch")

        policy = parse_policy(envelope["policy"])

        if policy.github_repository_id != identity["github_repository_id"]:
            raise ValueError("policy_repository_identity_mismatch")

        root = Path(root).resolve()

        checkout_head = (
            run_git(
                root,
                "rev-parse",
                "--verify",
                "HEAD",
            )
            .decode("ascii")
            .strip()
        )

        if checkout_head != identity["head_sha"]:
            raise ValueError("checkout_identity_mismatch")

        result = documentation_preflight(
            root,
            identity["base_sha"],
            identity["head_sha"],
            policy,
        )

        report["state"] = result.state
        report["reasons"] = list(result.reasons)
        report["preflight"] = result.to_dict()

    except ValueError, TypeError, KeyError, OSError, AttributeError:
        report["reasons"] = ["trusted_preflight_unavailable"]

    report["elapsed_seconds"] = round(
        perf_counter() - started,
        6,
    )

    return report


def sanitize_git_environment():
    for key in tuple(os.environ):
        if key.startswith("GIT_") or key in {
            "QUANTCI_API_TOKEN",
            "GH_TOKEN",
            "GITHUB_TOKEN",
        }:
            os.environ.pop(key, None)

    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
    os.environ["GIT_TERMINAL_PROMPT"] = "0"


def read_json(path):
    from backend.app.intelligence.unified_evidence import decode_evidence

    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_RESPONSE_BYTES + 1)

    return decode_evidence(raw)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "mode",
        choices=("policy", "analyze"),
    )

    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--policy-file", type=Path)

    args = parser.parse_args()

    if not sys.flags.isolated:
        parser.error("Python isolated mode is required")

    trusted_root = Path(__file__).resolve().parents[2]

    os.chdir(trusted_root)
    sys.path.insert(0, str(trusted_root))

    try:
        event = read_json(os.environ["GITHUB_EVENT_PATH"])
    except ValueError, KeyError, OSError:
        event = {}

    if args.mode == "policy":
        report = policy_envelope(event, os.environ)

    else:
        if args.root is None or args.policy_file is None:
            parser.error("Target root and policy file are required")

        target = args.root.resolve()

        if (
            target == trusted_root
            or target.is_relative_to(trusted_root)
            or trusted_root.is_relative_to(target)
        ):
            parser.error("Analyzer and target must be separate")

        sanitize_git_environment()

        try:
            envelope = read_json(args.policy_file)
        except ValueError, OSError:
            envelope = {}

        report = analyze_shadow(
            target,
            event,
            os.environ,
            envelope,
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)

    args.output.write_text(
        json.dumps(report, sort_keys=True, indent=2),
        encoding="utf-8",
    )

    if args.mode == "analyze":
        print(f"Preflight state: {report['state']}")
        print(f"Elapsed seconds: {report['elapsed_seconds']}")
        print("Full-suite execution remains required")


if __name__ == "__main__":
    main()
