import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from backend.app.intelligence.change_classifier import path_categories
from backend.app.intelligence.commit_diff import validate_path
from backend.app.intelligence.commit_semantics import CommitSemanticResult, read_blob

VERSION = "quantci-documentation-v1"
MAX_DOCUMENT_BYTES = 128_000
MAX_RANGE_BYTES = 1_000_000


def approved_path(path: str) -> str:
    validate_path(path)
    if (
        len(path) > 256
        or not re.fullmatch(r"[A-Za-z0-9_./ -]+\.md", path)
        or any(p.startswith(".") or p.endswith((" ", ".")) for p in path.split("/"))
        or path_categories(path) != {"documentation"}
    ):
        raise ValueError("Expected an exact Markdown documentation path")
    return path


@dataclass(frozen=True)
class DocumentationPolicy:
    repository_id: UUID
    github_repository_id: str
    paths: frozenset[str]

    def __post_init__(self):
        if not re.fullmatch(r"[1-9][0-9]{0,29}", self.github_repository_id):
            raise ValueError("Invalid GitHub repository identity")
        if len(self.paths) > 100:
            raise ValueError("Documentation path limit exceeded")
        for path in self.paths:
            approved_path(path)

    @property
    def revision(self):
        payload = [
            VERSION,
            str(self.repository_id),
            self.github_repository_id,
            sorted(self.paths),
        ]
        return hashlib.sha256(json.dumps(payload).encode()).hexdigest()


@dataclass(frozen=True)
class DocumentationAssessment:
    analyzer_version: str
    state: str
    reasons: tuple[str, ...]
    checked_paths: tuple[str, ...]


def assess_documentation(
    root: Path, semantics: CommitSemanticResult, policy: DocumentationPolicy | None
) -> DocumentationAssessment:
    reasons = set()
    checked = []
    remaining = MAX_RANGE_BYTES
    if not semantics.files:
        reasons.add("empty_change_inventory")
    if policy is None:
        reasons.add("documentation_policy_unavailable")
    for item in semantics.files:
        change = item.change
        if change.change_type != "modified" or change.previous_path is not None:
            reasons.add("unsupported_documentation_change")
            continue
        if change.previous_mode != "100644" or change.current_mode != "100644":
            reasons.add("unsupported_documentation_mode")
            continue
        if path_categories(change.path) != {
            "documentation"
        } or not change.path.endswith(".md"):
            reasons.add("non_documentation_change")
            continue
        if policy is None or change.path not in policy.paths:
            reasons.add("documentation_path_unapproved")
            continue
        try:
            for blob in (change.previous_blob, change.current_blob):
                content = read_blob(
                    root, blob, "100644", min(remaining, MAX_DOCUMENT_BYTES)
                )
                remaining -= len(content)
                if any(
                    ord(c) < 32 and c not in "\t\r\n" for c in content.decode("utf-8")
                ):
                    raise ValueError("Document contains control characters")
        except OSError, ValueError:
            reasons.add("documentation_content_unverified")
            break
        checked.append(change.path)
    return DocumentationAssessment(
        VERSION,
        "unknown" if reasons else "documentation_only_candidate",
        tuple(sorted(reasons)),
        tuple(sorted(checked)),
    )
