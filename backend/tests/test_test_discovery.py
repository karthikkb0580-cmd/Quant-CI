from backend.app.intelligence.test_discovery import discover_tests
from backend.app.intelligence.execution_policy import evaluate_execution


def test_python_function_discovery(tmp_path):
    path = tmp_path / "test_example.py"
    path.write_text(
        "def test_one():\n"
        "    assert True\n"
        "\n"
        "def helper():\n"
        "    pass\n",
        encoding="utf-8",
    )

    result = discover_tests(tmp_path)

    assert result["test_file_count"] == 1
    assert result["python_test_case_count"] == 1
    assert result["python_test_cases"][0]["name"] == "test_one"


def test_python_class_discovery(tmp_path):
    path = tmp_path / "test_example.py"
    path.write_text(
        "class TestExample:\n"
        "    def test_method(self):\n"
        "        assert True\n",
        encoding="utf-8",
    )

    result = discover_tests(tmp_path)

    assert result["python_test_case_count"] == 1
    assert "TestExample::test_method" in (
        result["python_test_cases"][0]["id"]
    )


def test_github_actions_detection(tmp_path):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)

    (workflows / "tests.yml").write_text(
        "name: Tests\n",
        encoding="utf-8",
    )

    result = discover_tests(tmp_path)

    assert result["ci_configuration_count"] == 1
    assert result["ci_configurations"][0]["provider"] == "GitHub Actions"


def test_javascript_test_file(tmp_path):
    (tmp_path / "app.test.ts").write_text(
        "test('works', () => {})",
        encoding="utf-8",
    )

    result = discover_tests(tmp_path)

    assert result["test_file_count"] == 1
    assert result["python_test_case_count"] == 0


def test_excluded_dependencies(tmp_path):
    node_modules = tmp_path / "node_modules"
    node_modules.mkdir()

    (node_modules / "test_bad.py").write_text(
        "def test_bad(): pass",
        encoding="utf-8",
    )

    result = discover_tests(tmp_path)

    assert result["test_file_count"] == 0


def test_execution_disabled_by_default():
    decision = evaluate_execution(source="github")

    assert decision.allowed is False
    assert decision.isolation_required is True


def test_execution_still_disabled_with_flags():
    decision = evaluate_execution(
        source="github",
        isolated=True,
        network_disabled=True,
        resource_limits=True,
    )

    assert decision.allowed is False


def test_empty_project(tmp_path):
    result = discover_tests(tmp_path)

    assert result["test_file_count"] == 0
    assert result["python_test_case_count"] == 0
    assert result["execution_performed"] is False
