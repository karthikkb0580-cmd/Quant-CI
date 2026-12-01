import ast
from collections import Counter
from pathlib import Path

MAX_SOURCE_BYTES = 2_000_000
MAX_ANALYSIS_FILES = 10_000

EXCLUDED_DIRECTORIES = {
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

MANIFEST_FILES = {
    "requirements.txt",
    "pyproject.toml",
    "Pipfile",
    "setup.py",
    "package.json",
    "Cargo.toml",
    "go.mod",
}


def _walk_project(root: Path):
    root = root.resolve()

    if not root.is_dir():
        raise ValueError("Project directory does not exist")

    import os

    visited = 0

    for current, directories, filenames in os.walk(
        root,
        topdown=True,
        followlinks=False,
    ):
        current_path = Path(current)

        directories[:] = sorted(
            directory
            for directory in directories
            if directory not in EXCLUDED_DIRECTORIES
            and not (current_path / directory).is_symlink()
        )

        for filename in sorted(filenames):
            path = current_path / filename

            if path.is_symlink() or not path.is_file():
                continue

            visited += 1

            if visited > MAX_ANALYSIS_FILES:
                raise ValueError("Project exceeds analysis file limit")

            yield path


def _node_complexity(node):
    complexity = 1

    for child in ast.walk(node):
        if isinstance(
            child,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.IfExp,
                ast.ExceptHandler,
                ast.Assert,
                ast.Match,
            ),
        ):
            complexity += 1

        elif isinstance(child, ast.BoolOp):
            complexity += max(0, len(child.values) - 1)

        elif isinstance(child, ast.comprehension):
            complexity += 1 + len(child.ifs)

        elif isinstance(child, ast.match_case):
            complexity += 1

    return complexity


def _nesting_depth(node):
    branching = (
        ast.If,
        ast.For,
        ast.AsyncFor,
        ast.While,
        ast.Try,
        ast.With,
        ast.AsyncWith,
        ast.Match,
    )

    def visit(current, depth):
        maximum = depth

        for child in ast.iter_child_nodes(current):
            if (
                isinstance(
                    child,
                    (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                )
                and child is not node
            ):
                continue

            next_depth = depth + 1 if isinstance(child, branching) else depth
            maximum = max(maximum, visit(child, next_depth))

        return maximum

    return visit(node, 0)


def _functions(tree):
    functions = []

    def visit(node, prefix=""):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + ".")

            elif isinstance(
                child,
                (ast.FunctionDef, ast.AsyncFunctionDef),
            ):
                functions.append(
                    {
                        "name": prefix + child.name,
                        "line": child.lineno,
                        "lines_of_code": (child.end_lineno - child.lineno + 1),
                        "cyclomatic_complexity": _node_complexity(child),
                        "nesting_depth": _nesting_depth(child),
                        "async": isinstance(child, ast.AsyncFunctionDef),
                    }
                )

                visit(child, prefix + child.name + ".")

            else:
                visit(child, prefix)

    visit(tree)

    return functions


def _imports(tree):
    imports = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])

        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imports.add(node.module.split(".")[0])

    return sorted(imports)


def _security_indicators(tree):
    findings = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        name = None

        if isinstance(node.func, ast.Name):
            name = node.func.id

        elif isinstance(node.func, ast.Attribute) and isinstance(
            node.func.value, ast.Name
        ):
            name = node.func.value.id + "." + node.func.attr

        if name in {"eval", "exec"}:
            findings.append(
                {
                    "line": node.lineno,
                    "rule": "dynamic_code_execution",
                    "severity": "medium",
                    "message": f"Call to {name} requires review",
                }
            )

        elif name in {"pickle.load", "pickle.loads"}:
            findings.append(
                {
                    "line": node.lineno,
                    "rule": "unsafe_deserialization",
                    "severity": "medium",
                    "message": "Pickle deserialization requires trusted input",
                }
            )

        elif name in {"os.system", "os.popen"}:
            findings.append(
                {
                    "line": node.lineno,
                    "rule": "shell_execution",
                    "severity": "medium",
                    "message": "Shell command execution requires review",
                }
            )

        elif name in {
            "subprocess.run",
            "subprocess.call",
            "subprocess.Popen",
        }:
            shell_true = any(
                keyword.arg == "shell"
                and isinstance(keyword.value, ast.Constant)
                and keyword.value.value is True
                for keyword in node.keywords
            )

            if shell_true:
                findings.append(
                    {
                        "line": node.lineno,
                        "rule": "subprocess_shell_true",
                        "severity": "medium",
                        "message": "Subprocess shell=True requires review",
                    }
                )

    return findings


def analyze_python_file(path: Path):
    if path.stat().st_size > MAX_SOURCE_BYTES:
        return {
            "status": "skipped",
            "reason": "source_file_too_large",
        }

    try:
        source = path.read_text(encoding="utf-8")
    except UnicodeError, OSError:
        return {
            "status": "skipped",
            "reason": "source_unreadable",
        }

    try:
        tree = ast.parse(source, filename=path.name)
    except SyntaxError, ValueError:
        return {
            "status": "syntax_error",
            "reason": "python_parse_failed",
        }

    functions = _functions(tree)
    imports = _imports(tree)
    findings = _security_indicators(tree)

    max_complexity = max(
        (item["cyclomatic_complexity"] for item in functions),
        default=0,
    )

    max_nesting = max(
        (item["nesting_depth"] for item in functions),
        default=0,
    )

    lines = len(source.splitlines())

    complexity_points = min(40, max_complexity * 2)
    nesting_points = min(20, max_nesting * 4)
    size_points = min(20, lines // 50)
    security_points = min(20, len(findings) * 5)

    risk_score = min(
        100,
        complexity_points + nesting_points + size_points + security_points,
    )

    return {
        "status": "analyzed",
        "lines_of_code": lines,
        "function_count": len(functions),
        "functions": functions,
        "imports": imports,
        "security_indicators": findings,
        "max_complexity": max_complexity,
        "max_nesting_depth": max_nesting,
        "risk_score": risk_score,
        "risk_level": (
            "high" if risk_score >= 70 else "medium" if risk_score >= 35 else "low"
        ),
    }


def analyze_repository_static(root: Path):
    root = root.resolve()

    files = []
    import_counts = Counter()
    security_count = 0
    analyzed_count = 0
    skipped_count = 0
    syntax_error_count = 0
    manifests = []

    for path in _walk_project(root):
        relative = path.relative_to(root).as_posix()

        if path.name in MANIFEST_FILES:
            manifests.append(relative)

        if path.suffix.lower() != ".py":
            continue

        result = analyze_python_file(path)

        if result["status"] == "analyzed":
            analyzed_count += 1
            import_counts.update(result["imports"])
            security_count += len(result["security_indicators"])

        elif result["status"] == "skipped":
            skipped_count += 1

        elif result["status"] == "syntax_error":
            syntax_error_count += 1

        files.append(
            {
                "path": relative,
                **result,
            }
        )

    analyzed_files = [item for item in files if item["status"] == "analyzed"]

    average_risk = (
        round(
            sum(item["risk_score"] for item in analyzed_files) / len(analyzed_files),
            2,
        )
        if analyzed_files
        else 0.0
    )

    return {
        "analysis_type": "static_ast",
        "execution_performed": False,
        "risk_score_type": "heuristic_not_probability",
        "python_files": len(files),
        "analyzed_files": analyzed_count,
        "skipped_files": skipped_count,
        "syntax_error_files": syntax_error_count,
        "security_indicator_count": security_count,
        "average_risk_score": average_risk,
        "imports": dict(sorted(import_counts.items())),
        "dependency_manifests": sorted(manifests),
        "files": files,
    }
