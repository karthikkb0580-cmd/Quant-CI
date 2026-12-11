import subprocess

import pytest

from backend.app.intelligence.change_classifier import classify_commit
from backend.app.intelligence.commit_dependency_graph import (
    build_commit_dependency_graph,
)
from backend.app.intelligence.commit_semantics import analyze_commit_semantics
from backend.app.intelligence.core_discovery import discover_core
from backend.app.intelligence.dynamic_uncertainty import (
    assess_dynamic_nonimpact,
    inspect_dynamic_source,
    scan_dynamic_snapshot,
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

    (tmp_path / "auth.py").write_text(
        "def authenticate(user): return user is not None\n",
        encoding="utf-8",
    )

    (tmp_path / "formatter.py").write_text(
        "def format_text(value): return str(value)\n",
        encoding="utf-8",
    )

    base = commit(tmp_path, "Initial repository")

    (tmp_path / "formatter.py").write_text(
        "def format_text(value): return repr(value)\n",
        encoding="utf-8",
    )

    head = commit(tmp_path, "Change formatting")

    return tmp_path, base, head


def assess(root, base, head):
    return assess_dynamic_nonimpact(
        root,
        classify_commit(analyze_commit_semantics(root, base, head)),
        build_commit_dependency_graph(root, base),
        build_commit_dependency_graph(root, head),
        discover_core(root, base),
        discover_core(root, head),
    )


@pytest.mark.parametrize(
    "source,expected",
    [
        (
            "__import__('utility')",
            "dynamic_import",
        ),
        (
            "import importlib as loader",
            "dynamic_dependency_module",
        ),
        (
            "from importlib import import_module as load",
            "dynamic_import",
        ),
        (
            "getattr(service, name)",
            "runtime_reflection",
        ),
        (
            "setattr(service, name, value)",
            "runtime_reflection",
        ),
        (
            "eval(expression)",
            "runtime_code_execution",
        ),
        (
            "exec(source)",
            "runtime_code_execution",
        ),
        (
            "importlib.metadata.entry_points()",
            "plugin_discovery",
        ),
        (
            "from utility import *",
            "wildcard_import",
        ),
        (
            "sys.modules[name] = module",
            "runtime_module_resolution",
        ),
        (
            "def __getattr__(name): return None",
            "dynamic_attribute_resolution",
        ),
        (
            "from builtins import getattr as lookup",
            "runtime_reflection",
        ),
    ],
)
def test_dynamic_signals(source, expected):
    result = inspect_dynamic_source(
        "service.py",
        source,
    )

    assert any(item.kind == expected for item in result)


def test_ordinary_static_source():
    result = inspect_dynamic_source(
        "service.py",
        "import utility\ndef format_text(value): return str(value)",
    )

    assert result == ()


def test_source_is_not_executed():
    result = inspect_dynamic_source(
        "service.py",
        "raise RuntimeError('Do not execute')",
    )

    assert result == ()


def test_comments_and_strings_do_not_trigger_findings():
    result = inspect_dynamic_source(
        "service.py",
        'VALUE = "getattr importlib exec"',
    )

    assert result == ()


def test_static_candidate_preserved(repository):
    root, base, head = repository

    result = assess(root, base, head)

    assert result.state == "static_nonimpact_candidate"
    assert result.full_suite_required
    assert "no_recognized_dynamic_dependency_signals" in result.reasons


def test_dynamic_change_blocks_candidate(repository):
    root, base, _ = repository

    (root / "formatter.py").write_text(
        "def format_text(value): return getattr(value, 'name')\n",
        encoding="utf-8",
    )

    head = commit(root, "Introduce runtime reflection")

    result = assess(root, base, head)

    assert result.state == "unknown"
    assert result.full_suite_required
    assert "dynamic_dependency_detected" in result.reasons


def test_immutable_dynamic_snapshot(repository):
    root, _, head = repository

    (root / "formatter.py").write_text(
        "import importlib\n",
        encoding="utf-8",
    )

    committed = scan_dynamic_snapshot(root, head)

    assert committed.complete
    assert not committed.findings

    new_head = commit(root, "Introduce dynamic import")

    changed = scan_dynamic_snapshot(root, new_head)

    assert changed.complete
    assert changed.uncertainty_present


def test_invalid_source_marks_scan_incomplete(repository):
    root, _, _ = repository

    (root / "broken.py").write_text(
        "def invalid(",
        encoding="utf-8",
    )

    head = commit(root, "Invalid source")

    result = scan_dynamic_snapshot(root, head)

    assert not result.complete
    assert result.uncertainty_present
    assert "broken.py:dynamic_analysis_failed" in result.unresolved


def test_file_limit_is_conservative(repository, monkeypatch):
    root, _, head = repository

    monkeypatch.setattr(
        "backend.app.intelligence.dynamic_uncertainty.MAX_DYNAMIC_FILES",
        1,
    )

    result = scan_dynamic_snapshot(root, head)

    assert not result.complete
    assert "dynamic_file_limit" in result.unresolved


def test_source_limit_is_conservative(repository, monkeypatch):
    root, _, head = repository

    monkeypatch.setattr(
        "backend.app.intelligence.dynamic_uncertainty.MAX_DYNAMIC_BYTES",
        1,
    )

    result = scan_dynamic_snapshot(root, head)

    assert result.uncertainty_present
    assert not result.complete


def test_findings_limit_is_conservative(repository, monkeypatch):
    root, _, _ = repository

    (root / "dynamic.py").write_text(
        "eval(value)\nexec(source)\n",
        encoding="utf-8",
    )

    head = commit(root, "Multiple dynamic operations")

    monkeypatch.setattr(
        "backend.app.intelligence.dynamic_uncertainty.MAX_DYNAMIC_FINDINGS",
        1,
    )

    result = scan_dynamic_snapshot(root, head)

    assert not result.complete
    assert "dynamic_findings_limit" in result.unresolved


def test_existing_dynamic_dependency_blocks_isolation(repository):
    root, _, _ = repository

    (root / "auth.py").write_text(
        "def authenticate(user): return getattr(user, 'allowed')\n",
        encoding="utf-8",
    )

    base = commit(root, "Introduce dynamic authentication")

    (root / "formatter.py").write_text(
        "def format_text(value): return str(value).strip()\n",
        encoding="utf-8",
    )

    head = commit(root, "Change isolated formatting")

    result = assess(root, base, head)

    assert result.state == "unknown"
    assert "dynamic_dependency_detected" in result.reasons
    assert result.full_suite_required


def test_core_impact_has_priority(repository):
    root, base, _ = repository

    (root / "auth.py").write_text(
        "def authenticate(user): return bool(user)\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify authentication")

    result = assess(root, base, head)

    assert result.state == "core_affected"
    assert result.full_suite_required
