import ast
import os
from pathlib import Path

EXCLUDED = {
    ".git",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".next",
    "dist",
    "build",
    "target",
    "coverage",
    ".tox",
}

MAX_FILES = 10000
MAX_FILE_BYTES = 2_000_000

CI_FILES = {
    ".gitlab-ci.yml": "GitLab CI",
    "Jenkinsfile": "Jenkins",
    "azure-pipelines.yml": "Azure Pipelines",
    ".circleci/config.yml": "CircleCI",
    "bitbucket-pipelines.yml": "Bitbucket Pipelines",
}

TEST_CONFIGS = {
    "pytest.ini": "pytest",
    "tox.ini": "tox",
    "conftest.py": "pytest",
    "jest.config.js": "Jest",
    "jest.config.ts": "Jest",
    "vitest.config.ts": "Vitest",
    "vitest.config.js": "Vitest",
    "playwright.config.ts": "Playwright",
    "playwright.config.js": "Playwright",
    "pom.xml": "Maven",
    "build.gradle": "Gradle",
    "build.gradle.kts": "Gradle",
}


def _walk(root):
    root = Path(root).resolve()

    if not root.is_dir():
        raise ValueError("Project directory does not exist")

    count = 0

    for current, directories, filenames in os.walk(
        root, topdown=True, followlinks=False
    ):
        current = Path(current)

        directories[:] = sorted(
            directory
            for directory in directories
            if directory not in EXCLUDED and not (current / directory).is_symlink()
        )

        for filename in sorted(filenames):
            path = current / filename

            if path.is_symlink() or not path.is_file():
                continue

            count += 1

            if count > MAX_FILES:
                raise ValueError("Project exceeds discovery file limit")

            yield path


def _python_tests(path):
    if path.stat().st_size > MAX_FILE_BYTES:
        return [], "file_too_large"

    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except UnicodeError, OSError, SyntaxError, ValueError:
        return [], "parse_failed"

    tests = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("test_"):
                tests.append(
                    {
                        "id": f"{path.name}::{node.name}",
                        "name": node.name,
                        "line": node.lineno,
                        "kind": "function",
                    }
                )

        elif isinstance(node, ast.ClassDef):
            if not node.name.startswith("Test"):
                continue

            for child in node.body:
                if isinstance(
                    child, (ast.FunctionDef, ast.AsyncFunctionDef)
                ) and child.name.startswith("test_"):
                    tests.append(
                        {
                            "id": (f"{path.name}::{node.name}::{child.name}"),
                            "name": child.name,
                            "line": child.lineno,
                            "kind": "method",
                        }
                    )

    return tests, None


def _test_file(path):
    name = path.name.lower()

    return (
        name.startswith("test_")
        and name.endswith(".py")
        or name.endswith(
            (
                "_test.py",
                ".test.js",
                ".test.jsx",
                ".test.ts",
                ".test.tsx",
                ".spec.js",
                ".spec.jsx",
                ".spec.ts",
                ".spec.tsx",
            )
        )
    )


def discover_tests(root):
    root = Path(root).resolve()

    test_files = []
    test_cases = []
    ci_configs = []
    framework_configs = []
    skipped_files = []

    for path in _walk(root):
        relative = path.relative_to(root).as_posix()
        name = path.name

        if relative.startswith(".github/workflows/") and (
            name.endswith((".yml", ".yaml"))
        ):
            ci_configs.append(
                {
                    "path": relative,
                    "provider": "GitHub Actions",
                }
            )

        elif relative in CI_FILES:
            ci_configs.append(
                {
                    "path": relative,
                    "provider": CI_FILES[relative],
                }
            )

        if name in TEST_CONFIGS:
            framework_configs.append(
                {
                    "path": relative,
                    "framework": TEST_CONFIGS[name],
                }
            )

        if not _test_file(path):
            continue

        test_files.append(relative)

        if path.suffix.lower() != ".py":
            continue

        cases, error = _python_tests(path)

        if error:
            skipped_files.append(
                {
                    "path": relative,
                    "reason": error,
                }
            )
            continue

        for case in cases:
            case["id"] = f"{relative}::{case['id'].split('::', 1)[1]}"
            case["file"] = relative
            test_cases.append(case)

    return {
        "analysis_type": "static_test_discovery",
        "execution_performed": False,
        "test_file_count": len(test_files),
        "python_test_case_count": len(test_cases),
        "ci_configuration_count": len(ci_configs),
        "test_files": sorted(test_files),
        "python_test_cases": test_cases,
        "ci_configurations": ci_configs,
        "framework_configurations": framework_configs,
        "skipped_files": skipped_files,
        "limitations": [
            "Parameterized tests may expand into multiple runtime cases",
            "Dynamically generated tests cannot be fully discovered statically",
            "JavaScript test cases are not individually parsed",
            "CI workflow commands are not executed",
        ],
    }
