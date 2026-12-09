import pytest

from backend.app.intelligence.change_classifier import (
    classify_commit,
    classify_file,
    path_categories,
)
from backend.app.intelligence.commit_diff import ChangedFile
from backend.app.intelligence.commit_semantics import (
    CommitSemanticResult,
    FileSemanticResult,
)
from backend.app.intelligence.semantic_diff import compare_python


def make_report(
    path,
    before="VALUE = 1",
    after="VALUE = 2",
    previous_path=None,
    change_type="modified",
    previous_mode="100644",
    current_mode="100644",
    supported=True,
):
    change = ChangedFile(
        path=path,
        change_type=change_type,
        previous_path=previous_path,
        previous_blob="a" * 40,
        current_blob="b" * 40,
        previous_mode=previous_mode,
        current_mode=current_mode,
    )

    return FileSemanticResult(
        change=change,
        status="analyzed" if supported else "unsupported",
        semantic=compare_python(before, after) if supported else None,
        reason=None if supported else "non_python_change",
    )


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("README.md", "documentation"),
        ("docs/guide.md", "documentation"),
        ("frontend/style.css", "presentation"),
        ("backend/service.py", "application_logic"),
        ("backend/tests/test_service.py", "test"),
        ("backend/auth.py", "security"),
        ("backend/database.py", "database"),
        ("migrations/001.sql", "database"),
        ("requirements.txt", "dependency"),
        ("package-lock.json", "dependency"),
        (".github/workflows/ci.yml", "ci_cd"),
        (".env.production", "configuration"),
        ("Dockerfile", "configuration"),
        ("assets/image.png", "unknown"),
        ("frontend/service.spec.ts", "test"),
    ],
)
def test_path_categories(path, expected):
    assert expected in path_categories(path)


def test_multiple_categories():
    result = path_categories("backend/auth/config.py")

    assert {"security", "configuration", "application_logic"} <= result


def test_renamed_security_file():
    report = make_report(
        "backend/utils.py",
        previous_path="backend/auth.py",
        change_type="renamed",
    )

    result = classify_file(report)

    assert "security" in result.categories
    assert "file_renamed" in result.signals


def test_signature_change():
    report = make_report(
        "service.py",
        before="def run(x): return x",
        after="def run(x, y): return x",
    )

    assert "symbol_signature_changed" in classify_file(report).signals


def test_decorator_change():
    report = make_report(
        "service.py",
        before="@requires_admin\ndef run(): pass",
        after="def run(): pass",
    )

    assert "decorators_changed" in classify_file(report).signals


def test_import_change():
    report = make_report(
        "service.py",
        before="import json",
        after="import yaml",
    )

    assert "imports_changed" in classify_file(report).signals


def test_file_mode_change():
    report = make_report(
        "service.py",
        previous_mode="100644",
        current_mode="100755",
    )

    assert "file_mode_changed" in classify_file(report).signals


def test_unsupported_file_mode():
    report = make_report(
        "service.py",
        current_mode="120000",
    )

    result = classify_file(report)

    assert result.analysis_unresolved
    assert "unsupported_file_mode" in result.signals


def test_unsupported_change_remains_unresolved():
    report = make_report(
        "frontend/component.tsx",
        supported=False,
    )

    result = classify_file(report)

    assert result.analysis_unresolved
    assert "semantic_analysis_unavailable" in result.signals


def test_unchanged_ast_is_not_equivalence():
    report = make_report(
        "service.py",
        before="VALUE = 1",
        after="VALUE = 1\n# Formatting",
    )

    result = classify_file(report)

    assert "ast_unchanged_not_proven_equivalent" in result.signals


def test_documentation_is_only_candidate():
    report = CommitSemanticResult(
        base_sha="a" * 40,
        head_sha="b" * 40,
        complete=False,
        files=(make_report("README.md", supported=False),),
    )

    result = classify_commit(report)

    assert result.documentation_candidate
    assert result.analysis_unresolved


def test_mixed_commit_not_documentation():
    report = CommitSemanticResult(
        base_sha="a" * 40,
        head_sha="b" * 40,
        complete=False,
        files=(
            make_report("README.md", supported=False),
            make_report("backend/auth.py"),
        ),
    )

    result = classify_commit(report)

    assert not result.documentation_candidate
    assert result.risk_signals_present
    assert "security" in result.categories
    assert "documentation" in result.categories


def test_empty_commit_not_documentation():
    report = CommitSemanticResult(
        base_sha="a" * 40,
        head_sha="a" * 40,
        complete=True,
        files=(),
    )

    result = classify_commit(report)

    assert not result.documentation_candidate
    assert result.categories == ()


def test_deterministic_classification():
    report = make_report("backend/auth.py")

    assert classify_file(report) == classify_file(report)
