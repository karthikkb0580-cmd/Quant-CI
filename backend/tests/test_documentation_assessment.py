from uuid import UUID

import pytest

from backend.app.continuous.schemas import Policy
from backend.app.intelligence.commit_diff import CommitDiffError
from backend.app.intelligence.commit_semantics import analyze_commit_semantics
from backend.app.intelligence.documentation import (
    DocumentationPolicy,
    assess_documentation,
)
from backend.tests.test_commit_diff import commit, git
from integrations.quantci_ci import client
from integrations.quantci_ci.core_impact import analyze_checkout


@pytest.fixture
def project(tmp_path):
    git(tmp_path, "init")
    git(tmp_path, "config", "user.name", "QuantCI Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/guide.md").write_bytes(b"Before\n")
    (tmp_path / "app.py").write_bytes(b"VALUE = 1\n")
    policy = DocumentationPolicy(UUID(int=1), "42", frozenset({"docs/guide.md"}))
    return tmp_path, commit(tmp_path, "Base"), policy


def test_verified_docs_are_shadow_only(project):
    root, base, policy = project
    (root / "docs/guide.md").write_bytes(b"After\n")
    head = commit(root, "Update guide")
    (root / "docs/guide.md").write_bytes(b"\xff")
    report = analyze_checkout(root, base, head, documentation_policy=policy)
    unified = report["unified_impact"]
    assert unified["state"] == "documentation_only_candidate"
    assert unified["documentation"]["checked_paths"] == ("docs/guide.md",)
    assert unified["repository_id"] == str(policy.repository_id)
    assert unified["documentation_policy_revision"] == policy.revision
    assert unified["full_suite_required"] and report["state"] == "unknown"
    assert not unified["completeness"]["python_semantics"]
    assert analyze_checkout(root, base, head)["unified_impact"]["state"] == "unknown"


@pytest.mark.parametrize("bad", [b"\xff", b"binary\x00data", b"x" * 128_001])
@pytest.mark.parametrize("which", ["base", "head"])
def test_rejects_unverified_blob_on_either_side(project, bad, which):
    root, base, policy = project
    file = root / "docs/guide.md"
    file.write_bytes(bad)
    bad_sha = commit(root, "Unverified content")
    if which == "base":
        file.write_bytes(b"valid")
        base, head = bad_sha, commit(root, "Replace content")
    else:
        head = bad_sha
    assessment = assess_documentation(
        root, analyze_commit_semantics(root, base, head), policy
    )
    assert assessment.state == "unknown"
    assert "documentation_content_unverified" in assessment.reasons


@pytest.mark.parametrize("mode", ["100755", "120000", "160000"])
def test_git_config_cannot_hide_mixed_changes(project, mode):
    root, base, policy = project
    if mode == "160000":
        object_id = base
    else:
        object_id = git(root, "rev-parse", "HEAD:docs/guide.md")
    git(root, "update-index", "--add", "--cacheinfo", f"{mode},{object_id},other.md")
    (root / "docs/guide.md").write_text("after")
    git(root, "add", "docs/guide.md")
    git(root, "commit", "-m", "Mixed changes")
    head = git(root, "rev-parse", "HEAD")
    git(root, "config", "diff.ignoreSubmodules", "all")
    git(root, "config", "diff.relative", "true")
    semantics = analyze_commit_semantics(root / "docs", base, head)
    assert {entry.change.path for entry in semantics.files} == {
        "docs/guide.md",
        "other.md",
    }
    assert assess_documentation(root, semantics, policy).state == "unknown"


@pytest.mark.parametrize("operation", ["rename", "delete", "add", "executable"])
def test_unsupported_document_changes(project, operation):
    root, base, policy = project
    if operation == "rename":
        git(root, "mv", "docs/guide.md", "docs/new.md")
    elif operation == "delete":
        git(root, "rm", "docs/guide.md")
    elif operation == "add":
        (root / "docs/new.md").write_text("new")
        git(root, "add", "docs/new.md")
    else:
        git(root, "update-index", "--chmod=+x", "docs/guide.md")
    git(root, "commit", "-m", operation)
    head = git(root, "rev-parse", "HEAD")
    assert (
        assess_documentation(
            root, analyze_commit_semantics(root, base, head), policy
        ).state
        == "unknown"
    )


def test_missing_snapshot_cannot_qualify(project):
    root, base, policy = project
    with pytest.raises(CommitDiffError):
        analyze_checkout(root, "f" * 40, base, documentation_policy=policy)


@pytest.mark.parametrize(
    "path",
    [
        "docs/../guide.md",
        "docs/*.md",
        "docs/x.md ",
        ".github/readme.md",
        "docs/settings.md",
        "docs/\\file.md",
        "app.py",
    ],
)
def test_policy_accepts_only_exact_document_paths(path):
    with pytest.raises(ValueError):
        Policy(approved_documentation_paths=[path])


def test_ci_policy_bound_to_registered_repository_and_event(monkeypatch):
    api = client.Api("https://example.invalid", "test", str(UUID(int=1)))
    record = {
        "id": api.repository_id,
        "external_id": "42",
        "provider": "github",
        "status": "active",
        "repository_owner": "Example",
        "name": "project",
        "policy": {"approved_documentation_paths": ["README.md"]},
    }
    monkeypatch.setattr(api, "request", lambda path: record)
    for key, value in {
        "GITHUB_REPOSITORY_ID": "42",
        "GITHUB_SHA": "a" * 40,
        "GITHUB_EVENT_NAME": "push",
        "GITHUB_REPOSITORY": "example/project",
    }.items():
        monkeypatch.setenv(key, value)
    assert client.repository_documentation_policy(api, "a" * 40)["paths"] == [
        "README.md"
    ]
    assert client.repository_documentation_policy(api, "b" * 40) is None
    monkeypatch.setenv("GITHUB_REPOSITORY_ID", "43")
    assert client.repository_documentation_policy(api, "a" * 40) is None
    monkeypatch.setenv("GITHUB_REPOSITORY_ID", "42")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    assert client.repository_documentation_policy(api, "a" * 40) is None


def test_real_documentation_evidence_validation(project):
    import json

    from backend.app.intelligence.unified_evidence import validate_worker_evidence

    root, base, policy = project

    (root / "docs/guide.md").write_bytes(b"Updated documentation")

    head = commit(root, "Validate documentation evidence")

    report = analyze_checkout(
        root,
        base,
        head,
        documentation_policy=policy,
    )

    expected = {
        "repository_id": str(policy.repository_id),
        "github_repository_id": policy.github_repository_id,
        "paths": sorted(policy.paths),
    }

    validated = validate_worker_evidence(
        json.dumps(report),
        base,
        head,
        expected,
    )

    assert validated["unified_impact"]["state"] == "documentation_only_candidate"
    assert validated["unified_impact"]["full_suite_required"] is True
    assert validated["state"] == "unknown"
