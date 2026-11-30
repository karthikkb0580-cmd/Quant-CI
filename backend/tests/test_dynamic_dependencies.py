from pathlib import Path

from backend.app.intelligence.dynamic_dependencies import (
    detect_dynamic_dependencies,
)


def test_detects_subprocess(tmp_path):
    path = tmp_path / "test_dynamic.py"
    path.write_text(
        "import subprocess\nsubprocess.Popen(['python', '-c', 'print(1)'])\n",
        encoding="utf-8",
    )

    result = detect_dynamic_dependencies(path)

    assert result["dynamic"] is True
    assert "subprocess.Popen" in result["signals"]


def test_detects_embedded_import_code(tmp_path):
    path = tmp_path / "test_imports.py"
    path.write_text(
        'import subprocess\n'
        'IMPORT_TEST = b"import click\\nclick.echo(1)"\n'
        'subprocess.Popen(["python", "-"])\n',
        encoding="utf-8",
    )

    result = detect_dynamic_dependencies(path)

    assert result["dynamic"] is True
    assert "embedded_import_code" in result["signals"]


def test_static_test_is_not_dynamic(tmp_path):
    path = tmp_path / "test_static.py"
    path.write_text(
        "from click.core import Context\n"
        "def test_context():\n"
        "    assert Context is not None\n",
        encoding="utf-8",
    )

    result = detect_dynamic_dependencies(path)

    assert result["dynamic"] is False


def test_detects_importlib(tmp_path):
    path = tmp_path / "test_dynamic_import.py"
    path.write_text(
        "import importlib\n"
        "def test_import():\n"
        "    importlib.import_module('click.core')\n",
        encoding="utf-8",
    )

    result = detect_dynamic_dependencies(path)

    assert result["dynamic"] is True
    assert "importlib.import_module" in result["signals"]


def test_unparseable_test_is_uncertain(tmp_path):
    path = tmp_path / "test_invalid.py"
    path.write_text(
        "def broken(:\n",
        encoding="utf-8",
    )

    result = detect_dynamic_dependencies(path)

    assert result["dynamic"] is True
    assert "unparseable_test" in result["signals"]
