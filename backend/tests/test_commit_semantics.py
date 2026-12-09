import subprocess

import pytest

from backend.app.intelligence.commit_semantics import (
    analyze_commit_semantics,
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
    git(tmp_path, "init")
    git(tmp_path, "config", "user.name", "QuantCI Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")

    path = tmp_path / "service.py"

    path.write_text(
        "def calculate():\n    return 10\n",
        encoding="utf-8",
    )

    return tmp_path, commit(tmp_path, "Initial commit")


def test_actual_commit_semantic_analysis(repository):
    root, base = repository

    (root / "service.py").write_text(
        "def calculate():\n    return 20\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify function")

    result = analyze_commit_semantics(root, base, head)

    assert result.complete
    assert result.base_sha == base
    assert result.head_sha == head
    assert len(result.files) == 1

    report = result.files[0]

    assert report.status == "analyzed"
    assert report.semantic.ast_changed
    assert report.semantic.symbols[0].name == "calculate"
    assert report.semantic.symbols[0].implementation_changed


def test_working_tree_is_not_analyzed(repository):
    root, base = repository

    (root / "service.py").write_text(
        "def calculate():\n    return 999\n",
        encoding="utf-8",
    )

    result = analyze_commit_semantics(root, base, base)

    assert result.complete
    assert result.files == ()


def test_added_source(repository):
    root, base = repository

    (root / "new.py").write_text(
        "def new():\n    return True",
        encoding="utf-8",
    )

    head = commit(root, "Add source")

    result = analyze_commit_semantics(root, base, head)

    assert result.complete
    assert result.files[0].semantic.symbols[0].change_type == "added"


def test_deleted_source(repository):
    root, base = repository

    (root / "service.py").unlink()

    head = commit(root, "Remove source")

    result = analyze_commit_semantics(root, base, head)

    assert result.complete
    assert result.files[0].semantic.symbols[0].change_type == "deleted"


def test_non_python_change(repository):
    root, base = repository

    (root / "README.md").write_text(
        "Documentation",
        encoding="utf-8",
    )

    head = commit(root, "Documentation")

    result = analyze_commit_semantics(root, base, head)

    assert not result.complete
    assert result.files[0].status == "unsupported"


def test_invalid_python_is_incomplete(repository):
    root, base = repository

    (root / "service.py").write_text(
        "def invalid(",
        encoding="utf-8",
    )

    head = commit(root, "Invalid Python")

    result = analyze_commit_semantics(root, base, head)

    assert not result.complete
    assert result.files[0].status == "incomplete"


def test_renamed_source(repository):
    root, base = repository

    git(root, "mv", "service.py", "renamed.py")

    head = commit(root, "Rename source")

    result = analyze_commit_semantics(root, base, head)

    assert result.complete
    assert result.files[0].change.change_type == "renamed"
    assert not result.files[0].semantic.ast_changed


def test_file_limit(repository, monkeypatch):
    root, base = repository

    (root / "service.py").write_text(
        "VALUE = 20",
        encoding="utf-8",
    )

    head = commit(root, "Modify source")

    monkeypatch.setattr(
        "backend.app.intelligence.commit_semantics.MAX_PYTHON_FILES",
        0,
    )

    result = analyze_commit_semantics(root, base, head)

    assert not result.complete
    assert result.files[0].reason == "file_analysis_limit"


def test_source_budget(repository, monkeypatch):
    root, base = repository

    (root / "service.py").write_text(
        "VALUE = 20",
        encoding="utf-8",
    )

    head = commit(root, "Modify source")

    monkeypatch.setattr(
        "backend.app.intelligence.commit_semantics.MAX_TOTAL_SOURCE_BYTES",
        1,
    )

    result = analyze_commit_semantics(root, base, head)

    assert not result.complete
    assert result.files[0].reason == "source_acquisition_failed"
