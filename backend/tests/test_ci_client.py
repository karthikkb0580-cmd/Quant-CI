import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from backend.app.continuous.junit import parse_junit
from integrations.quantci_ci.client import Api, sanitize_report

ROOT = Path(__file__).resolve().parents[2]


def test_actual_pytest_report_keeps_parameter_ids_and_failure_exit(tmp_path):
    tests = tmp_path / "test_sample.py"
    tests.write_text(
        'import pytest\n@pytest.mark.parametrize("value", [1, 2])\ndef test_example(value):\n    assert value == 1, "PRIVATE_FAILURE_MESSAGE"\n',
        encoding="utf-8",
    )
    output = tmp_path / "safe-report.xml"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "integrations.quantci_ci.client",
            "--commit",
            "abcdef1234567",
            "--report",
            str(output),
            "--",
            str(tests),
            "--rootdir",
            str(tmp_path),
            "-q",
        ],
        cwd=ROOT,
        env={
            key: value
            for key, value in os.environ.items()
            if not key.startswith("QUANTCI_API_")
        },
        capture_output=True,
        text=True,
        timeout=40,
        check=False,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert output.is_file()
    assert "PRIVATE_FAILURE_MESSAGE" not in output.read_text()
    records = parse_junit(output.read_bytes())
    assert {record.canonical_id for record in records} == {
        "test_sample.py::test_example[1]",
        "test_sample.py::test_example[2]",
    }
    assert {record.status for record in records} == {"passed", "failed"}


@pytest.mark.parametrize("malformed", [False, True])
def test_selection_resolution_failure_executes_full_suite(tmp_path, malformed):
    tests = tmp_path / "test_sample.py"
    tests.write_text(
        "def test_a():\n    assert True\ndef test_b():\n    assert True\n",
        encoding="utf-8",
    )
    selection = tmp_path / "selection.json"
    selection.write_text(
        json.dumps(
            {
                "execution_mode": "selective",
                "feasible": True,
                "execution_tests": ["missing"],
                "candidates": [],
            }
        ),
        encoding="utf-8",
    )
    manifest = tmp_path / "manifest.json"
    if malformed:
        selection.write_text("{broken json", encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "integrations.quantci_ci.pytest_plugin",
            str(tests),
            "--rootdir",
            str(tmp_path),
            "--quantci-selection",
            str(selection),
            "--quantci-manifest",
            str(manifest),
            "-q",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert len(json.loads(manifest.read_text())["executed_ids"]) == 2
    assert json.loads(manifest.read_text())["selective"] is False


@pytest.mark.parametrize(
    "url",
    [
        "http://remote.example",
        "https://user:secret@example.com",
        "https://example.com/path",
        "https://example.com?key=x",
    ],
)
def test_remote_client_rejects_unsafe_api_configuration(url):
    with pytest.raises(ValueError):
        Api(url, "token", "00000000-0000-0000-0000-000000000001")


def test_report_sanitization_removes_logs_and_other_properties(tmp_path):
    path = tmp_path / "report.xml"
    path.write_text(
        '<testsuite><testcase name="a"><properties><property name="secret" value="SECRET"/></properties><error message="SECRET">SECRET</error><system-out>SECRET</system-out></testcase></testsuite>'
    )
    assert "SECRET" not in sanitize_report(path)


def test_required_ingestion_without_credentials_fails_a_passing_run(tmp_path):
    tests = tmp_path / "test_ok.py"
    tests.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "integrations.quantci_ci.client",
            "--commit",
            "abcdef1234567",
            "--require-ingestion",
            "--report",
            str(tmp_path / "report.xml"),
            "--",
            str(tests),
            "--rootdir",
            str(tmp_path),
            "-q",
        ],
        cwd=ROOT,
        env={
            key: value
            for key, value in os.environ.items()
            if not key.startswith("QUANTCI_API_")
        },
        capture_output=True,
        text=True,
        timeout=40,
        check=False,
    )
    assert "1 passed" in result.stdout
    assert result.returncode == 1


def test_filtered_collection_is_not_full_suite_evidence(tmp_path):
    tests = tmp_path / "test_filtered.py"
    tests.write_text(
        "def test_a():\n    pass\ndef test_b():\n    pass\n", encoding="utf-8"
    )
    manifest = tmp_path / "manifest.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "integrations.quantci_ci.pytest_plugin",
            str(tests),
            "--rootdir",
            str(tmp_path),
            "--quantci-manifest",
            str(manifest),
            "-k",
            "test_a",
            "-q",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0
    assert json.loads(manifest.read_text())["complete"] is False
