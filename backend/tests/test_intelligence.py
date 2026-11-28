import pytest

from backend.app.intelligence.detector import (
    analyze_project,
    detect_test_file,
)
from backend.app.intelligence.github import (
    GitHubImportError,
    validate_github_url,
)


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/owner/repository",
        "https://github.com/owner/repository.git",
    ],
)
def test_valid_github_urls(url):
    result = validate_github_url(url)

    assert result == "https://github.com/owner/repository.git"


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/owner/repository",
        "https://evil.com/owner/repository",
        "https://github.com.evil.com/owner/repository",
        "https://github.com/owner/repository/extra",
        "https://github.com/owner/repository?token=secret",
        "https://user:pass@github.com/owner/repository",
        "https://github.com:8443/owner/repository",
        "file:///etc/passwd",
        "https://github.com/../repository",
    ],
)
def test_invalid_github_urls(url):
    with pytest.raises(GitHubImportError):
        validate_github_url(url)


def test_python_project_detection(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()

    (tmp_path / "src" / "main.py").write_text("print('hello')")
    (tmp_path / "tests" / "test_main.py").write_text(
        "def test_ok(): assert True"
    )
    (tmp_path / "pytest.ini").write_text("[pytest]")

    result = analyze_project(tmp_path)

    assert result["languages"]["Python"] == 2
    assert result["test_files"] == 1
    assert "pytest" in result["frameworks"]


def test_javascript_project_detection(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()

    (tmp_path / "src" / "app.js").write_text("console.log('ok')")
    (tmp_path / "tests" / "app.test.js").write_text("test('ok', () => {})")
    (tmp_path / "jest.config.js").write_text("module.exports = {}")

    result = analyze_project(tmp_path)

    assert result["languages"]["JavaScript"] == 3
    assert result["test_files"] == 1
    assert "Jest" in result["frameworks"]


def test_excluded_directories(tmp_path):
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "src").mkdir()

    (tmp_path / "node_modules" / "dependency.js").write_text("ignored")
    (tmp_path / "src" / "main.py").write_text("print('ok')")

    result = analyze_project(tmp_path)

    assert result["total_files"] == 1
    assert result["languages"]["Python"] == 1


def test_test_file_detection():
    from pathlib import Path

    assert detect_test_file(Path("tests/test_api.py"))
    assert detect_test_file(Path("src/app.test.ts"))
    assert detect_test_file(Path("src/App.spec.tsx"))
    assert not detect_test_file(Path("src/main.py"))


def test_empty_project(tmp_path):
    result = analyze_project(tmp_path)

    assert result["total_files"] == 0
    assert result["languages"] == {}
    assert result["frameworks"] == []
