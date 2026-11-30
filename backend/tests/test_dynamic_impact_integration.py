from pathlib import Path

from backend.app.intelligence.test_impact import analyze_test_impact


def test_dynamic_subprocess_test_is_selected(tmp_path):
    root = tmp_path

    (root / "src" / "click").mkdir(parents=True)
    (root / "tests").mkdir()

    (root / "src" / "click" / "__init__.py").write_text(
        "from .core import echo\n",
        encoding="utf-8",
    )

    (root / "src" / "click" / "core.py").write_text(
        "def echo(value):\n    return value\n",
        encoding="utf-8",
    )

    (root / "tests" / "test_imports.py").write_text(
        'import subprocess\n'
        'IMPORT_TEST = b"import click\\nclick.echo(1)"\n'
        'def test_light_imports():\n'
        '    subprocess.Popen(["python", "-"])\n',
        encoding="utf-8",
    )

    result = analyze_test_impact(
        root,
        ["src/click/core.py"],
    )

    selected = {
        item["path"]: item
        for item in result["selected_tests"]
    }

    assert "tests/test_imports.py" in selected
    assert result["conservative_fallback"] is True
    assert result["execution_performed"] is False
    assert any(
        "tests/test_imports.py" in reason
        for reason in result["uncertainty_reasons"]
    )


def test_static_test_preserves_dependency_selection(tmp_path):
    root = tmp_path

    (root / "src" / "demo").mkdir(parents=True)
    (root / "tests").mkdir()

    (root / "src" / "demo" / "core.py").write_text(
        "VALUE = 1\n",
        encoding="utf-8",
    )

    (root / "tests" / "test_core.py").write_text(
        "from demo.core import VALUE\n"
        "def test_value():\n"
        "    assert VALUE == 1\n",
        encoding="utf-8",
    )

    result = analyze_test_impact(
        root,
        ["src/demo/core.py"],
    )

    selected = {
        item["path"]: item
        for item in result["selected_tests"]
    }

    assert "tests/test_core.py" in selected
    assert selected["tests/test_core.py"]["reason"] == "import_dependency"
    assert result["execution_performed"] is False
