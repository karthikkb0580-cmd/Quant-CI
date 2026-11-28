from collections import Counter
from pathlib import Path


LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".c": "C",
    ".h": "C/C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin",
}

EXCLUDED_DIRS = {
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

MAX_ANALYSIS_FILES = 10000


def detect_test_file(path: Path) -> bool:
    name = path.name.lower()
    parts = {part.lower() for part in path.parts}

    if name.startswith("test_") and name.endswith(".py"):
        return True

    if name.endswith("_test.py"):
        return True

    if name.endswith((".test.js", ".spec.js", ".test.ts", ".spec.ts")):
        return True

    if name.endswith((".test.jsx", ".spec.jsx", ".test.tsx", ".spec.tsx")):
        return True

    if name.endswith(("test.java", "tests.java")):
        return True

    if "tests" in parts or "__tests__" in parts:
        return path.suffix.lower() in LANGUAGES

    return False


def detect_frameworks(root: Path, files: list[Path]) -> list[str]:
    frameworks = set()

    names = {path.name.lower() for path in files}

    if "pytest.ini" in names or "conftest.py" in names:
        frameworks.add("pytest")

    if "jest.config.js" in names or "jest.config.ts" in names:
        frameworks.add("Jest")

    if "vitest.config.js" in names or "vitest.config.ts" in names:
        frameworks.add("Vitest")

    if "pom.xml" in names or "build.gradle" in names:
        frameworks.add("JUnit (possible)")

    for path in files:
        name = path.name.lower()

        if name.startswith("test_") and name.endswith(".py"):
            frameworks.add("pytest/unittest (possible)")

        if name.endswith((".test.js", ".spec.js", ".test.ts", ".spec.ts")):
            frameworks.add("Jest/Vitest (possible)")

        if name.endswith(("test.java", "tests.java")):
            frameworks.add("JUnit (possible)")

    return sorted(frameworks)


def analyze_project(root: Path) -> dict:
    root = Path(root).resolve()

    if not root.is_dir():
        raise ValueError("Project directory does not exist")

    language_counts = Counter()
    source_files = []
    test_files = []
    all_files = []

    for path in root.rglob("*"):
        if path.is_symlink():
            continue

        if any(part.lower() in EXCLUDED_DIRS for part in path.relative_to(root).parts):
            continue

        if not path.is_file():
            continue

        if len(all_files) >= MAX_ANALYSIS_FILES:
            raise ValueError("Project contains too many files")

        relative = path.relative_to(root)
        all_files.append(relative)

        language = LANGUAGES.get(path.suffix.lower())

        if language:
            language_counts[language] += 1

            if detect_test_file(relative):
                test_files.append(relative.as_posix())
            else:
                source_files.append(relative.as_posix())

    frameworks = detect_frameworks(root, all_files)

    return {
        "total_files": len(all_files),
        "source_files": len(source_files),
        "test_files": len(test_files),
        "languages": dict(language_counts.most_common()),
        "frameworks": frameworks,
        "test_file_paths": sorted(test_files)[:100],
        "analysis_type": "static",
    }
