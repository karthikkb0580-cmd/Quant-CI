from pathlib import Path

from backend.app.intelligence.static_analysis import (
    analyze_python_file,
    analyze_repository_static,
)


def test_simple_python_analysis(tmp_path):
    path = tmp_path / "example.py"
    path.write_text(
        "import os\n"
        "def hello(value):\n"
        "    if value:\n"
        "        return True\n"
        "    return False\n",
        encoding="utf-8",
    )

    result = analyze_python_file(path)

    assert result["status"] == "analyzed"
    assert result["function_count"] == 1
    assert result["functions"][0]["cyclomatic_complexity"] >= 2
    assert "os" in result["imports"]


def test_security_indicators(tmp_path):
    path = tmp_path / "unsafe.py"
    path.write_text(
        "import pickle\n"
        "value = eval('1 + 1')\n"
        "pickle.loads(b'data')\n",
        encoding="utf-8",
    )

    result = analyze_python_file(path)

    rules = {
        item["rule"]
        for item in result["security_indicators"]
    }

    assert "dynamic_code_execution" in rules
    assert "unsafe_deserialization" in rules


def test_syntax_error(tmp_path):
    path = tmp_path / "broken.py"
    path.write_text(
        "def broken(:\n",
        encoding="utf-8",
    )

    result = analyze_python_file(path)

    assert result["status"] == "syntax_error"


def test_dependency_manifest(tmp_path):
    (tmp_path / "requirements.txt").write_text(
        "fastapi\n",
        encoding="utf-8",
    )

    result = analyze_repository_static(tmp_path)

    assert "requirements.txt" in result["dependency_manifests"]


def test_excluded_directories(tmp_path):
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "bad.py").write_text(
        "eval('1')",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "print('ok')",
        encoding="utf-8",
    )

    result = analyze_repository_static(tmp_path)

    assert result["python_files"] == 1
    assert result["security_indicator_count"] == 0


def test_no_code_execution(tmp_path):
    marker = tmp_path / "executed.txt"

    (tmp_path / "dangerous.py").write_text(
        f"open({str(marker)!r}, 'w').write('executed')",
        encoding="utf-8",
    )

    analyze_repository_static(tmp_path)

    assert not marker.exists()


def test_risk_score_bounds(tmp_path):
    path = tmp_path / "complex.py"
    path.write_text(
        "def example(x):\n"
        "    if x:\n"
        "        for i in range(5):\n"
        "            if i:\n"
        "                eval('1')\n",
        encoding="utf-8",
    )

    result = analyze_python_file(path)

    assert 0 <= result["risk_score"] <= 100
    assert result["risk_level"] in {"low", "medium", "high"}


def test_empty_repository(tmp_path):
    result = analyze_repository_static(tmp_path)

    assert result["python_files"] == 0
    assert result["average_risk_score"] == 0
    assert result["files"] == []
