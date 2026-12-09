import subprocess
from pathlib import Path

import pytest

from backend.app.intelligence.commit_diff import (
    CommitDiffError,
    acquire_commit_diff,
    parse_raw_diff,
)


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout.strip()


def commit(root: Path, message: str) -> str:
    git(root, "add", "--all")
    git(root, "commit", "--no-gpg-sign", "-m", message)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path):
    git(tmp_path, "init")
    git(tmp_path, "config", "user.name", "QuantCI Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")

    (tmp_path / "core.py").write_text(
        "VALUE = 1\n",
        encoding="utf-8",
    )

    (tmp_path / "remove.py").write_text(
        "REMOVE = True\n",
        encoding="utf-8",
    )

    (tmp_path / "original.py").write_text(
        "def original():\n    return 100\n",
        encoding="utf-8",
    )

    base = commit(tmp_path, "Initial repository")

    return tmp_path, base


def test_modified_file(repository):
    root, base = repository

    (root / "core.py").write_text(
        "VALUE = 2\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify core")

    result = acquire_commit_diff(root, base, head)

    assert result.base_sha == base
    assert result.head_sha == head
    assert len(result.changed_files) == 1

    changed = result.changed_files[0]

    assert changed.path == "core.py"
    assert changed.change_type == "modified"
    assert changed.previous_blob != changed.current_blob


def test_added_file(repository):
    root, base = repository

    (root / "new.py").write_text(
        "NEW = True\n",
        encoding="utf-8",
    )

    head = commit(root, "Add file")

    result = acquire_commit_diff(root, base, head)

    assert len(result.changed_files) == 1
    assert result.changed_files[0].path == "new.py"
    assert result.changed_files[0].change_type == "added"


def test_deleted_file(repository):
    root, base = repository

    (root / "remove.py").unlink()

    head = commit(root, "Delete file")

    result = acquire_commit_diff(root, base, head)

    assert len(result.changed_files) == 1
    assert result.changed_files[0].path == "remove.py"
    assert result.changed_files[0].change_type == "deleted"


def test_renamed_file(repository):
    root, base = repository

    git(root, "mv", "original.py", "renamed.py")

    head = commit(root, "Rename file")

    result = acquire_commit_diff(root, base, head)

    assert len(result.changed_files) == 1

    changed = result.changed_files[0]

    assert changed.path == "renamed.py"
    assert changed.previous_path == "original.py"
    assert changed.change_type == "renamed"


def test_multiple_changes(repository):
    root, base = repository

    (root / "core.py").write_text(
        "VALUE = 3\n",
        encoding="utf-8",
    )

    (root / "remove.py").unlink()

    (root / "README.md").write_text(
        "QuantCI\n",
        encoding="utf-8",
    )

    head = commit(root, "Multiple changes")

    result = acquire_commit_diff(root, base, head)

    changes = {item.path: item.change_type for item in result.changed_files}

    assert changes == {
        "core.py": "modified",
        "remove.py": "deleted",
        "README.md": "added",
    }


def test_unchanged_snapshot(repository):
    root, base = repository

    result = acquire_commit_diff(root, base, base)

    assert result.changed_files == ()


def test_filename_with_spaces(repository):
    root, base = repository

    (root / "new file.py").write_text(
        "VALUE = 1\n",
        encoding="utf-8",
    )

    head = commit(root, "Add spaced path")

    result = acquire_commit_diff(root, base, head)

    assert result.changed_files[0].path == "new file.py"


def test_working_tree_not_used(repository):
    root, base = repository

    (root / "core.py").write_text(
        "VALUE = 999\n",
        encoding="utf-8",
    )

    result = acquire_commit_diff(root, base, base)

    assert result.changed_files == ()


@pytest.mark.parametrize(
    "invalid_sha",
    [
        "HEAD",
        "main",
        "--help",
        "../secret",
        "",
        "1234567",
    ],
)
def test_invalid_commit_rejected(repository, invalid_sha):
    root, base = repository

    with pytest.raises(CommitDiffError):
        acquire_commit_diff(root, base, invalid_sha)


def test_unknown_commit_rejected(repository):
    root, base = repository

    with pytest.raises(CommitDiffError):
        acquire_commit_diff(root, base, "f" * len(base))


def test_invalid_repository(tmp_path):
    with pytest.raises(CommitDiffError):
        acquire_commit_diff(
            tmp_path,
            "a" * 40,
            "b" * 40,
        )


@pytest.mark.parametrize(
    "raw",
    [
        b"invalid",
        b"invalid\x00",
        b"\xff\x00",
    ],
)
def test_malformed_diff_rejected(raw):
    with pytest.raises(CommitDiffError):
        parse_raw_diff(raw)


def test_empty_diff():
    assert parse_raw_diff(b"") == ()
