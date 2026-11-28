import ast
import os
from collections import defaultdict, deque
from pathlib import Path, PurePosixPath

EXCLUDED = {
    ".git", ".venv", "venv", "env", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache",
    ".next", "dist", "build", "target", "coverage", ".tox",
}

MAX_FILES = 10000
MAX_SOURCE_BYTES = 2_000_000


def _normalize_path(value):
    if not isinstance(value, str):
        raise ValueError("Changed paths must be strings")

    if not value or "\x00" in value or "\\" in value:
        raise ValueError("Invalid changed path")

    path = PurePosixPath(value)

    if (
        path.is_absolute()
        or any(part in {"", ".", ".."} for part in value.split("/"))
        or ":" in value
    ):
        raise ValueError("Changed path must be repository-relative")

    return path.as_posix()


def _walk(root):
    count = 0

    for current, directories, filenames in os.walk(
        root,
        topdown=True,
        followlinks=False,
    ):
        current = Path(current)

        directories[:] = sorted(
            directory
            for directory in directories
            if directory not in EXCLUDED
            and not (current / directory).is_symlink()
        )

        for filename in sorted(filenames):
            path = current / filename

            if path.is_symlink() or not path.is_file():
                continue

            count += 1

            if count > MAX_FILES:
                raise ValueError("Project exceeds analysis file limit")

            yield path


def _module_name(relative):
    path = PurePosixPath(relative)

    if path.suffix != ".py":
        return None

    parts = list(path.with_suffix("").parts)

    if parts[-1] == "__init__":
        parts.pop()

    return ".".join(parts) if parts else None


def _is_test_file(relative):
    name = PurePosixPath(relative).name.lower()

    return (
        name.startswith("test_") and name.endswith(".py")
        or name.endswith("_test.py")
    )


def _imports(path, module_name, is_package):
    if path.stat().st_size > MAX_SOURCE_BYTES:
        return None

    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeError, OSError, ValueError):
        return None

    imports = set()

    package_parts = module_name.split(".") if module_name else []

    if not is_package and package_parts:
        package_parts.pop()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)

        elif isinstance(node, ast.ImportFrom):
            if node.level:
                keep = len(package_parts) - (node.level - 1)

                if keep < 0:
                    continue

                prefix = package_parts[:keep]
                suffix = node.module.split(".") if node.module else []
                target = ".".join(prefix + suffix)
            else:
                target = node.module or ""

            if target:
                imports.add(target)

            for alias in node.names:
                if alias.name != "*":
                    child = ".".join(
                        part for part in (target, alias.name) if part
                    )
                    if child:
                        imports.add(child)

    return imports


def _resolve_import(import_name, module_names):
    parts = import_name.split(".")

    for size in range(len(parts), 0, -1):
        candidate = ".".join(parts[:size])

        if candidate in module_names:
            return candidate

    return None


def analyze_test_impact(root, changed_files):
    root = Path(root).resolve()

    if not root.is_dir():
        raise ValueError("Project directory does not exist")

    if not isinstance(changed_files, list):
        raise ValueError("changed_files must be a list")

    if not changed_files:
        raise ValueError("At least one changed file is required")

    if len(changed_files) > 1000:
        raise ValueError("Too many changed files")

    changes = sorted(set(
        _normalize_path(item)
        for item in changed_files
    ))

    paths = {}
    modules = {}
    tests = set()

    for path in _walk(root):
        relative = path.relative_to(root).as_posix()
        paths[relative] = path

        if _is_test_file(relative):
            tests.add(relative)

        module = _module_name(relative)

        if module:
            modules[relative] = module

    module_names = set(modules.values())

    dependencies = defaultdict(set)
    parse_failures = set()

    for relative, module in modules.items():
        path = paths[relative]

        imported = _imports(
            path,
            module,
            path.name == "__init__.py",
        )

        if imported is None:
            parse_failures.add(relative)
            continue

        for name in imported:
            resolved = _resolve_import(name, module_names)

            if resolved and resolved != module:
                dependencies[module].add(resolved)

    changed_modules = {
        modules[relative]
        for relative in changes
        if relative in modules
    }

    selected = {}
    uncertain = False
    uncertainty_reasons = []

    for change in changes:
        if change not in paths:
            uncertain = True
            uncertainty_reasons.append(
                f"Changed file unavailable: {change}"
            )

        elif change in parse_failures:
            uncertain = True
            uncertainty_reasons.append(
                f"Changed Python file could not be parsed: {change}"
            )

        elif not change.endswith(".py"):
            uncertain = True
            uncertainty_reasons.append(
                f"Non-Python change requires conservative fallback: {change}"
            )

    if parse_failures:
        uncertain = True
        uncertainty_reasons.append(
            "One or more Python files could not be parsed"
        )

    reverse_dependencies = defaultdict(set)

    for module, imported_modules in dependencies.items():
        for imported in imported_modules:
            reverse_dependencies[imported].add(module)

    impacted_modules = set(changed_modules)
    queue = deque(
        (module, [module])
        for module in sorted(changed_modules)
    )

    impact_paths = {}

    while queue:
        module, chain = queue.popleft()

        for dependent in sorted(reverse_dependencies[module]):
            if dependent not in impacted_modules:
                impacted_modules.add(dependent)
                next_chain = chain + [dependent]
                impact_paths[dependent] = next_chain
                queue.append((dependent, next_chain))

    for test in sorted(tests):
        module = modules.get(test)

        if test in changes:
            selected[test] = {
                "reason": "test_file_changed",
                "dependency_chain": [],
            }

        elif module in changed_modules:
            selected[test] = {
                "reason": "changed_test_module",
                "dependency_chain": [module],
            }

        elif module in impacted_modules:
            selected[test] = {
                "reason": "import_dependency",
                "dependency_chain": impact_paths.get(module, [module]),
            }

    # Missing package resolution, dynamic imports, plugins, fixtures,
    # and external configuration can all invalidate static selection.
    # Conservative mode deliberately selects every discovered test.
    if uncertain:
        for test in sorted(tests):
            selected.setdefault(test, {
                "reason": "conservative_fallback",
                "dependency_chain": [],
            })

    return {
        "analysis_type": "static_test_impact",
        "execution_performed": False,
        "selection_guarantee": False,
        "changed_files": changes,
        "discovered_test_files": len(tests),
        "selected_test_files": len(selected),
        "selection_ratio": (
            round(len(selected) / len(tests), 4)
            if tests else 0.0
        ),
        "conservative_fallback": uncertain,
        "uncertainty_reasons": sorted(set(uncertainty_reasons)),
        "selected_tests": [
            {
                "path": test,
                **selected[test],
            }
            for test in sorted(selected)
        ],
        "limitations": [
            "Python import relationships are approximate",
            "Dynamic imports and runtime fixture relationships are not resolved",
            "Changed-file lists must be supplied by the caller",
            "Selection is not a guarantee of failure detection",
        ],
    }
