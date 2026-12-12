import json
import subprocess
import sys
from pathlib import Path
from uuid import UUID

import pytest

from backend.app.intelligence.documentation import DocumentationPolicy
from backend.app.intelligence.documentation_preflight import (
    documentation_preflight,
    parse_policy,
)

ROOT = Path(__file__).resolve().parents[2]

POLICY = DocumentationPolicy(
    UUID(int=1),
    "42",
    frozenset({"README.md", "docs/guide.md"}),
)


def git(root, *arguments):
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout.strip()


def commit(root, message):
    git(root, "add", "--all")
    git(root, "commit", "--no-gpg-sign", "-m", message)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path):
    root = tmp_path / "repository"
    root.mkdir()

    git(root, "init")
    git(root, "config", "user.name", "QuantCI Tests")
    git(root, "config", "user.email", "tests@example.invalid")
    git(root, "config", "core.autocrlf", "false")

    (root / "docs").mkdir()

    (root / "README.md").write_text("Before", encoding="utf-8")
    (root / "docs/guide.md").write_text("Guide", encoding="utf-8")
    (root / "app.py").write_text("VALUE = 1", encoding="utf-8")

    base = commit(root, "Initial commit")

    return root, base


def update_readme(root):
    (root / "README.md").write_text("After", encoding="utf-8")
    return commit(root, "Update documentation")


def test_documentation_candidate(repository):
    root, base = repository
    head = update_readme(root)

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "documentation_only_candidate"
    assert result.changed_paths == ("README.md",)
    assert result.checked_paths == ("README.md",)
    assert result.policy_revision == POLICY.revision
    assert result.full_suite_required
    assert not result.execution_authorized
    assert result.elapsed_seconds >= 0


def test_multiple_approved_documents(repository):
    root, base = repository

    (root / "README.md").write_text("Updated", encoding="utf-8")
    (root / "docs/guide.md").write_text("Updated", encoding="utf-8")

    head = commit(root, "Update approved documents")

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "documentation_only_candidate"
    assert set(result.checked_paths) == {
        "README.md",
        "docs/guide.md",
    }


def test_source_change_blocks_candidate(repository):
    root, base = repository

    (root / "app.py").write_text("VALUE = 2", encoding="utf-8")

    head = commit(root, "Source modification")

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "unknown"
    assert result.full_suite_required
    assert not result.execution_authorized


def test_mixed_changes_block_candidate(repository):
    root, base = repository

    (root / "README.md").write_text("Updated", encoding="utf-8")
    (root / "app.py").write_text("VALUE = 2", encoding="utf-8")

    head = commit(root, "Mixed changes")

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "unknown"
    assert not result.execution_authorized


def test_unapproved_document(repository):
    root, base = repository

    policy = DocumentationPolicy(
        UUID(int=1),
        "42",
        frozenset({"docs/guide.md"}),
    )

    head = update_readme(root)

    result = documentation_preflight(root, base, head, policy)

    assert result.state == "unknown"


def test_missing_policy(repository):
    root, base = repository
    head = update_readme(root)

    result = documentation_preflight(root, base, head, None)

    assert result.state == "unknown"
    assert not result.execution_authorized


def test_identical_commits(repository):
    root, base = repository

    result = documentation_preflight(root, base, base, POLICY)

    assert result.state == "unknown"


def test_missing_commit(repository):
    root, _base = repository
    head = update_readme(root)

    result = documentation_preflight(
        root,
        "f" * 40,
        head,
        POLICY,
    )

    assert result.state == "unknown"


def test_reverse_commit_range(repository):
    root, base = repository
    head = update_readme(root)

    result = documentation_preflight(root, head, base, POLICY)

    assert result.state == "unknown"


@pytest.mark.parametrize(
    "content",
    [
        b"\xff",
        b"binary\x00data",
        b"x" * 128_001,
    ],
)
def test_invalid_document_content(repository, content):
    root, base = repository

    (root / "README.md").write_bytes(content)

    head = commit(root, "Invalid document")

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "unknown"
    assert not result.execution_authorized


def test_deleted_document(repository):
    root, base = repository

    (root / "README.md").unlink()

    head = commit(root, "Delete documentation")

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "unknown"


def test_renamed_document(repository):
    root, base = repository

    git(root, "mv", "README.md", "other.md")

    head = commit(root, "Rename documentation")

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "unknown"


def test_executable_document(repository):
    root, base = repository

    git(root, "update-index", "--chmod=+x", "README.md")
    git(root, "commit", "--no-gpg-sign", "-m", "Change file mode")

    head = git(root, "rev-parse", "HEAD")

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "unknown"


def test_working_tree_does_not_override_commit_evidence(repository):
    root, base = repository
    head = update_readme(root)

    (root / "README.md").write_bytes(b"\xff")
    (root / "app.py").write_text("VALUE = 99", encoding="utf-8")

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "documentation_only_candidate"
    assert not result.execution_authorized


def test_mixed_change_does_not_read_source_blobs(
    repository,
    monkeypatch,
):
    root, base = repository

    (root / "app.py").write_text("VALUE = 2", encoding="utf-8")

    head = commit(root, "Source modification")

    def forbidden(*args, **kwargs):
        raise AssertionError("Mixed changes must not reach blob analysis")

    monkeypatch.setattr(
        "backend.app.intelligence.documentation_preflight.assess_documentation",
        forbidden,
    )

    result = documentation_preflight(root, base, head, POLICY)

    assert result.state == "unknown"


@pytest.mark.parametrize(
    "paths",
    [
        [],
        ["../README.md"],
        ["README.md", "README.md"],
        ["app.py"],
        [".github/README.md"],
        ["docs/*.md"],
    ],
)
def test_invalid_policy(paths):
    with pytest.raises(ValueError):
        parse_policy(
            {
                "repository_id": str(UUID(int=1)),
                "github_repository_id": "42",
                "paths": paths,
            }
        )


def test_isolated_runner_ignores_target_python_modules(repository):
    root, base = repository
    head = update_readme(root)

    package = root / "backend"
    package.mkdir()

    (package / "__init__.py").write_text(
        'raise RuntimeError("Target package executed")',
        encoding="utf-8",
    )

    policy = {
        "repository_id": str(POLICY.repository_id),
        "github_repository_id": POLICY.github_repository_id,
        "paths": sorted(POLICY.paths),
    }

    runner = ROOT / "scripts/validation/run_documentation_preflight.py"

    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(runner),
            str(root),
            base,
            head,
        ],
        input=json.dumps(policy),
        capture_output=True,
        text=True,
        cwd=root,
        check=True,
        timeout=60,
    )

    report = json.loads(completed.stdout)

    assert report["state"] == "documentation_only_candidate"
    assert report["full_suite_required"] is True
    assert report["execution_authorized"] is False
