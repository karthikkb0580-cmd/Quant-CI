import re
from dataclasses import dataclass
from pathlib import PurePosixPath

from backend.app.intelligence.commit_semantics import (
    CommitSemanticResult,
    FileSemanticResult,
)

CLASSIFIER_VERSION = "quantci-classifier-v1"

SECURITY_TERMS = frozenset(
    {
        "auth",
        "authentication",
        "authorization",
        "oauth",
        "jwt",
        "security",
        "permission",
        "permissions",
        "access",
        "credential",
        "credentials",
        "secret",
        "secrets",
        "session",
        "sessions",
        "rbac",
        "csrf",
        "crypto",
        "encryption",
    }
)

DATABASE_TERMS = frozenset(
    {
        "database",
        "db",
        "migration",
        "migrations",
        "alembic",
        "schema",
        "schemas",
    }
)

DEPENDENCY_FILES = frozenset(
    {
        "pyproject.toml",
        "poetry.lock",
        "uv.lock",
        "pipfile",
        "pipfile.lock",
        "setup.py",
        "setup.cfg",
        "package.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "cargo.toml",
        "cargo.lock",
        "go.mod",
        "go.sum",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
    }
)

CONFIG_FILES = frozenset(
    {
        "dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "compose.yml",
        "compose.yaml",
        "pytest.ini",
        "conftest.py",
        "tox.ini",
        "alembic.ini",
        "vercel.json",
        "render.yaml",
        "tsconfig.json",
        "makefile",
        ".gitignore",
        ".gitattributes",
        ".gitmodules",
        ".dockerignore",
        ".pre-commit-config.yaml",
        "codeowners",
    }
)

HIGH_RISK_CATEGORIES = frozenset(
    {
        "security",
        "database",
        "dependency",
        "configuration",
        "ci_cd",
        "unknown",
    }
)


@dataclass(frozen=True)
class FileClassification:
    path: str
    previous_path: str | None
    categories: tuple[str, ...]
    signals: tuple[str, ...]
    analysis_unresolved: bool


@dataclass(frozen=True)
class CommitClassification:
    base_sha: str
    head_sha: str
    classifier_version: str
    categories: tuple[str, ...]
    documentation_candidate: bool
    risk_signals_present: bool
    analysis_unresolved: bool
    files: tuple[FileClassification, ...]


def path_categories(path: str) -> set[str]:
    normalized = path.casefold()
    item = PurePosixPath(normalized)
    name = item.name
    suffix = item.suffix
    parts = item.parts

    tokens = set(re.findall(r"[a-z0-9]+", normalized))
    categories = set()

    if normalized.startswith((".github/", ".circleci/")) or name in {
        "jenkinsfile",
        ".gitlab-ci.yml",
        "azure-pipelines.yml",
    }:
        categories.add("ci_cd")

    if name in DEPENDENCY_FILES or (
        name.startswith("requirements") and suffix in {".txt", ".in"}
    ):
        categories.add("dependency")

    if (
        name in CONFIG_FILES
        or name.startswith((".env", "dockerfile"))
        or suffix in {".toml", ".ini", ".yaml", ".yml", ".json"}
        or tokens.intersection({"config", "configuration", "settings"})
    ):
        categories.add("configuration")

    if tokens.intersection(SECURITY_TERMS):
        categories.add("security")

    if suffix == ".sql" or tokens.intersection(DATABASE_TERMS):
        categories.add("database")

    if (
        "tests" in parts
        or "__tests__" in parts
        or name.startswith("test_")
        or name.endswith(
            (
                "_test.py",
                ".test.js",
                ".test.jsx",
                ".test.ts",
                ".test.tsx",
                ".spec.js",
                ".spec.ts",
                ".spec.tsx",
            )
        )
        or name == "conftest.py"
    ):
        categories.add("test")

    if suffix in {".css", ".scss", ".sass", ".less"}:
        categories.add("presentation")

    if suffix in {".md", ".rst", ".adoc"} and (
        len(parts) == 1 or parts[0] in {"docs", "documentation"}
    ):
        categories.add("documentation")

    if (
        suffix
        in {
            ".py",
            ".js",
            ".jsx",
            ".ts",
            ".tsx",
            ".java",
            ".go",
            ".rs",
            ".cpp",
            ".c",
        }
        and "test" not in categories
    ):
        categories.add("application_logic")

    if not categories:
        categories.add("unknown")

    return categories


def classify_file(report: FileSemanticResult) -> FileClassification:
    change = report.change
    categories = path_categories(change.path)

    if change.previous_path:
        categories.update(path_categories(change.previous_path))

    signals = set()

    if categories.intersection(HIGH_RISK_CATEGORIES):
        signals.add("sensitive_or_unknown_category")

    if change.change_type != "modified":
        signals.add(f"file_{change.change_type}")

    if (
        change.previous_mode != "000000"
        and change.current_mode != "000000"
        and change.previous_mode != change.current_mode
    ):
        signals.add("file_mode_changed")

    unsupported_mode = any(
        mode not in {"000000", "100644", "100755"}
        for mode in (change.previous_mode, change.current_mode)
    )

    if unsupported_mode:
        signals.add("unsupported_file_mode")

    unresolved = (
        unsupported_mode or report.status != "analyzed" or report.semantic is None
    )

    if unresolved:
        signals.add("semantic_analysis_unavailable")

    if report.semantic is not None:
        semantic = report.semantic

        if semantic.imports_changed:
            signals.add("imports_changed")

        if semantic.module_scope_changed:
            signals.add("module_scope_changed")

        if any(item.signature_changed for item in semantic.symbols):
            signals.add("symbol_signature_changed")

        if any(item.decorators_changed for item in semantic.symbols):
            signals.add("decorators_changed")

        if any(item.implementation_changed for item in semantic.symbols):
            signals.add("implementation_changed")

        if not semantic.ast_changed:
            signals.add("ast_unchanged_not_proven_equivalent")

    return FileClassification(
        path=change.path,
        previous_path=change.previous_path,
        categories=tuple(sorted(categories)),
        signals=tuple(sorted(signals)),
        analysis_unresolved=unresolved,
    )


def classify_commit(
    report: CommitSemanticResult,
) -> CommitClassification:
    files = tuple(classify_file(item) for item in report.files)

    categories = {category for item in files for category in item.categories}

    documentation_candidate = bool(files) and all(
        item.categories == ("documentation",) for item in files
    )

    return CommitClassification(
        base_sha=report.base_sha,
        head_sha=report.head_sha,
        classifier_version=CLASSIFIER_VERSION,
        categories=tuple(sorted(categories)),
        documentation_candidate=documentation_candidate,
        risk_signals_present=any(item.signals for item in files),
        analysis_unresolved=(
            not report.complete or any(item.analysis_unresolved for item in files)
        ),
        files=files,
    )
