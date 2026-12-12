from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter
from uuid import UUID

from backend.app.intelligence.commit_diff import (
    acquire_commit_diff,
    run_git,
)
from backend.app.intelligence.commit_semantics import (
    CommitSemanticResult,
    FileSemanticResult,
)
from backend.app.intelligence.documentation import (
    DocumentationPolicy,
    assess_documentation,
)

PREFLIGHT_VERSION = "quantci-documentation-preflight-v1"


@dataclass(frozen=True)
class PreflightResult:
    version: str
    base_sha: str
    head_sha: str
    repository_id: str | None
    github_repository_id: str | None
    policy_revision: str | None
    state: str
    reasons: tuple[str, ...]
    changed_paths: tuple[str, ...]
    checked_paths: tuple[str, ...]
    elapsed_seconds: float
    full_suite_required: bool = True
    execution_authorized: bool = False

    def to_dict(self):
        return asdict(self)


def parse_policy(payload):
    if not isinstance(payload, dict) or set(payload) != {
        "repository_id",
        "github_repository_id",
        "paths",
    }:
        raise ValueError("invalid_policy_structure")

    repository_id = payload["repository_id"]
    github_id = payload["github_repository_id"]
    paths = payload["paths"]

    if (
        not isinstance(repository_id, str)
        or not isinstance(github_id, str)
        or not isinstance(paths, list)
        or not 0 < len(paths) <= 100
        or not all(isinstance(path, str) for path in paths)
        or len(paths) != len(set(paths))
    ):
        raise ValueError("invalid_policy_values")

    identity = UUID(repository_id)

    if str(identity) != repository_id:
        raise ValueError("invalid_repository_identity")

    return DocumentationPolicy(
        identity,
        github_id,
        frozenset(paths),
    )


def documentation_preflight(
    root: Path,
    base_sha: str,
    head_sha: str,
    policy: DocumentationPolicy | None,
):
    started = perf_counter()
    changed = ()

    def result(state, reasons, checked=()):
        return PreflightResult(
            version=PREFLIGHT_VERSION,
            base_sha=base_sha,
            head_sha=head_sha,
            repository_id=str(policy.repository_id) if policy else None,
            github_repository_id=policy.github_repository_id if policy else None,
            policy_revision=policy.revision if policy else None,
            state=state,
            reasons=tuple(sorted(set(reasons))),
            changed_paths=changed,
            checked_paths=tuple(sorted(checked)),
            elapsed_seconds=round(perf_counter() - started, 6),
        )

    if policy is None or not policy.paths:
        return result("unknown", ("documentation_policy_unavailable",))

    if base_sha == head_sha:
        return result("unknown", ("empty_commit_range",))

    try:
        root = Path(root).resolve()

        inventory = acquire_commit_diff(
            root,
            base_sha,
            head_sha,
        )

        changed = tuple(sorted({item.path for item in inventory.changed_files}))

        try:
            run_git(
                root,
                "merge-base",
                "--is-ancestor",
                base_sha,
                head_sha,
            )
        except ValueError:
            return result("unknown", ("non_fast_forward_or_unverified_range",))

        if not changed:
            return result("unknown", ("empty_change_inventory",))

        if len(changed) > 100:
            return result("unknown", ("documentation_path_limit",))

        if not set(changed) <= policy.paths:
            return result("unknown", ("unapproved_or_non_documentation_change",))

        if any(
            item.change_type != "modified"
            or item.previous_path is not None
            or item.previous_mode != "100644"
            or item.current_mode != "100644"
            for item in inventory.changed_files
        ):
            return result("unknown", ("unsupported_documentation_change",))

        semantics = CommitSemanticResult(
            base_sha=inventory.base_sha,
            head_sha=inventory.head_sha,
            complete=False,
            files=tuple(
                FileSemanticResult(
                    change=item,
                    status="unsupported",
                    semantic=None,
                    reason="documentation_preflight",
                )
                for item in inventory.changed_files
            ),
        )

        assessment = assess_documentation(
            root,
            semantics,
            policy,
        )

        if assessment.state != "documentation_only_candidate":
            return result(
                "unknown",
                assessment.reasons,
                assessment.checked_paths,
            )

        if set(assessment.checked_paths) != set(changed):
            return result("unknown", ("incomplete_documentation_verification",))

        return result(
            "documentation_only_candidate",
            (),
            assessment.checked_paths,
        )

    except (
        OSError,
        ValueError,
        TypeError,
        RecursionError,
        OverflowError,
    ):
        return result("unknown", ("preflight_analysis_failed",))
