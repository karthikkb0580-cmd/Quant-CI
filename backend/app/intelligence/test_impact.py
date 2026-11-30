from collections import defaultdict, deque
from pathlib import Path, PurePosixPath

from backend.app.intelligence.module_graph import build_module_graph


def _normalize_path(value):
    if not isinstance(value, str):
        raise ValueError("Changed paths must be strings")

    if (
        not value
        or "\x00" in value
        or "\\" in value
        or ":" in value
    ):
        raise ValueError("Invalid changed path")

    parts = value.split("/")

    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError("Invalid changed path")

    path = PurePosixPath(value)

    if path.is_absolute():
        raise ValueError("Changed path must be repository-relative")

    return path.as_posix()


def _is_test(relative):
    name = PurePosixPath(relative).name.lower()

    return (
        name.startswith("test_") and name.endswith(".py")
        or name.endswith("_test.py")
    )


def analyze_test_impact(root, changed_files):
    root = Path(root).resolve()

    if not isinstance(changed_files, list):
        raise ValueError("changed_files must be a list")

    if not changed_files:
        raise ValueError("At least one changed file is required")

    if len(changed_files) > 1000:
        raise ValueError("Too many changed files")

    changes = sorted(set(
        _normalize_path(value)
        for value in changed_files
    ))

    graph = build_module_graph(root)

    paths = graph["paths"]
    path_to_module = graph["path_to_module"]
    dependencies = graph["dependencies"]

    tests = {
        relative
        for relative in paths
        if _is_test(relative)
    }

    uncertainty = []

    for changed in changes:
        if changed not in paths:
            uncertainty.append(
                f"Changed file unavailable: {changed}"
            )

        elif changed not in path_to_module:
            uncertainty.append(
                f"Change is not a resolved Python module: {changed}"
            )

    if graph["skipped"]:
        uncertainty.append(
            "One or more Python files could not be analyzed"
        )

    changed_modules = {
        path_to_module[path]
        for path in changes
        if path in path_to_module
    }

    reverse = defaultdict(set)

    for module, imported_modules in dependencies.items():
        for imported in imported_modules:
            reverse[imported].add(module)

    impacted = set(changed_modules)
    chains = {
        module: [module]
        for module in changed_modules
    }

    queue = deque(sorted(changed_modules))

    while queue:
        module = queue.popleft()

        for dependent in sorted(reverse[module]):
            if dependent not in impacted:
                impacted.add(dependent)
                chains[dependent] = (
                    chains[module] + [dependent]
                )
                queue.append(dependent)

    selected = {}

    for test in sorted(tests):
        module = path_to_module.get(test)

        if test in changes:
            selected[test] = {
                "reason": "test_file_changed",
                "dependency_chain": [],
            }

        elif module in impacted:
            selected[test] = {
                "reason": "import_dependency",
                "dependency_chain": chains.get(module, [module]),
            }

    # A central source change with no selected tests is suspicious.
    # Until coverage or historical outcomes are available, avoid
    # recommending that the entire suite be skipped.
    if changed_modules and tests and not selected:
        uncertainty.append(
            "No test dependency established for changed Python module"
        )

    from backend.app.intelligence.dynamic_dependencies import (
        detect_dynamic_dependencies,
    )

    dynamic_dependency_uncertainty = []

    if changed_modules:
        for test in sorted(tests):
            result = detect_dynamic_dependencies(root / test)

            if result["dynamic"]:
                dynamic_dependency_uncertainty.append(
                    f"{test}: {', '.join(result['signals'])}"
                )

                selected.setdefault(
                    test,
                    {
                        "reason": "dynamic_dependency_uncertainty",
                        "dependency_chain": [],
                    },
                )

    if dynamic_dependency_uncertainty:
        uncertainty.extend(dynamic_dependency_uncertainty)
    fallback = bool(uncertainty)

    if fallback:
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
        "conservative_fallback": fallback,
        "uncertainty_reasons": sorted(set(uncertainty)),
        "selected_tests": [
            {
                "path": test,
                **selected[test],
            }
            for test in sorted(selected)
        ],
        "limitations": [
            "Static imports do not prove test coverage",
            "Dynamic imports and fixtures may be missed",
            "Package resolution remains approximate",
            "Recommendations are experimental",
        ],
    }
