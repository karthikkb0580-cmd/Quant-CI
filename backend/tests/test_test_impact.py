import pytest

from backend.app.intelligence.test_impact import analyze_test_impact


def test_direct_dependency(tmp_path):
    (tmp_path / "service.py").write_text(
        "def work(): return True",
        encoding="utf-8",
    )

    (tmp_path / "test_service.py").write_text(
        "from service import work\n"
        "def test_work(): assert work()\n",
        encoding="utf-8",
    )

    result = analyze_test_impact(tmp_path, ["service.py"])

    assert result["selected_test_files"] == 1
    assert result["conservative_fallback"] is False


def test_transitive_dependency(tmp_path):
    (tmp_path / "core.py").write_text(
        "VALUE = 1",
        encoding="utf-8",
    )

    (tmp_path / "service.py").write_text(
        "from core import VALUE",
        encoding="utf-8",
    )

    (tmp_path / "test_service.py").write_text(
        "from service import VALUE\n"
        "def test_value(): assert VALUE == 1\n",
        encoding="utf-8",
    )

    result = analyze_test_impact(tmp_path, ["core.py"])

    assert result["selected_test_files"] == 1


def test_unrelated_test_not_selected(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "VALUE = 1",
        encoding="utf-8",
    )

    (tmp_path / "beta.py").write_text(
        "VALUE = 2",
        encoding="utf-8",
    )

    (tmp_path / "test_alpha.py").write_text(
        "from alpha import VALUE",
        encoding="utf-8",
    )

    (tmp_path / "test_beta.py").write_text(
        "from beta import VALUE",
        encoding="utf-8",
    )

    result = analyze_test_impact(tmp_path, ["alpha.py"])

    selected = {
        item["path"]
        for item in result["selected_tests"]
    }

    assert "test_alpha.py" in selected
    assert "test_beta.py" not in selected


def test_changed_test_selected(tmp_path):
    (tmp_path / "test_example.py").write_text(
        "def test_example(): pass",
        encoding="utf-8",
    )

    result = analyze_test_impact(
        tmp_path,
        ["test_example.py"],
    )

    assert result["selected_test_files"] == 1


def test_non_python_change_fallback(tmp_path):
    (tmp_path / "README.md").write_text(
        "Updated documentation",
        encoding="utf-8",
    )

    (tmp_path / "test_one.py").write_text(
        "def test_one(): pass",
        encoding="utf-8",
    )

    result = analyze_test_impact(
        tmp_path,
        ["README.md"],
    )

    assert result["conservative_fallback"] is True
    assert result["selected_test_files"] == 1


def test_missing_file_fallback(tmp_path):
    (tmp_path / "test_one.py").write_text(
        "def test_one(): pass",
        encoding="utf-8",
    )

    result = analyze_test_impact(
        tmp_path,
        ["deleted.py"],
    )

    assert result["conservative_fallback"] is True


def test_invalid_traversal(tmp_path):
    with pytest.raises(ValueError):
        analyze_test_impact(tmp_path, ["../secret.py"])


def test_no_execution(tmp_path):
    marker = tmp_path / "executed.txt"

    (tmp_path / "service.py").write_text(
        f"open({str(marker)!r}, 'w').write('executed')",
        encoding="utf-8",
    )

    (tmp_path / "test_service.py").write_text(
        "import service",
        encoding="utf-8",
    )

    analyze_test_impact(tmp_path, ["service.py"])

    assert not marker.exists()
