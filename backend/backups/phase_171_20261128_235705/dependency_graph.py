import ast
import os
from collections import defaultdict
from pathlib import Path

EXCLUDED = {
    ".git", ".venv", "venv", "env", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache",
    ".next", "dist", "build", "target", "coverage", ".tox",
}

MAX_FILES = 10000
MAX_SOURCE_BYTES = 2_000_000


def _module_from_path(relative):
    path = Path(relative)

    if path.suffix != ".py":
        return None

    parts = list(path.with_suffix("").parts)

    if parts[-1] == "__init__":
        parts.pop()

    return ".".join(parts) if parts else None


def _iter_python_files(root):
    count = 0

    for current, directories, filenames in os.walk(
        root,
        topdown=True,
        followlinks=False,
    ):
        current = Path(current)

        directories[:] = sorted(
            name
            for name in directories
            if name not in EXCLUDED
            and not (current / name).is_symlink()
        )

        for name in sorted(filenames):
            path = current / name

            if path.is_symlink() or not path.is_file():
                continue

            count += 1

            if count > MAX_FILES:
                raise ValueError("Project exceeds graph file limit")

            if path.suffix == ".py":
                yield path


def _resolve_import(name, modules):
    parts = name.split(".")

    for size in range(len(parts), 0, -1):
        candidate = ".".join(parts[:size])

        if candidate in modules:
            return candidate

    return None


def _imports(tree, module, is_package):
    dependencies = set()

    package_parts = module.split(".") if module else []

    if not is_package and package_parts:
        package_parts.pop()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                dependencies.add(alias.name)

        elif isinstance(node, ast.ImportFrom):
            if node.level:
                keep = len(package_parts) - node.level + 1

                if keep < 0:
                    continue

                prefix = package_parts[:keep]
                suffix = node.module.split(".") if node.module else []

                base = ".".join(prefix + suffix)

            else:
                base = node.module or ""

            if base:
                dependencies.add(base)

            for alias in node.names:
                if alias.name != "*":
                    candidate = ".".join(
                        item for item in (base, alias.name) if item
                    )

                    if candidate:
                        dependencies.add(candidate)

    return dependencies


def build_dependency_graph(root):
    root = Path(root).resolve()

    if not root.is_dir():
        raise ValueError("Project directory does not exist")

    module_paths = {}
    skipped = []

    for path in _iter_python_files(root):
        relative = path.relative_to(root).as_posix()
        module = _module_from_path(relative)

        if module:
            module_paths[module] = path

    modules = set(module_paths)
    edges = set()

    for module, path in sorted(module_paths.items()):
        relative = path.relative_to(root).as_posix()

        if path.stat().st_size > MAX_SOURCE_BYTES:
            skipped.append({
                "path": relative,
                "reason": "file_too_large",
            })
            continue

        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeError, OSError, ValueError):
            skipped.append({
                "path": relative,
                "reason": "parse_failed",
            })
            continue

        for imported in _imports(
            tree,
            module,
            path.name == "__init__.py",
        ):
            target = _resolve_import(imported, modules)

            if target and target != module:
                edges.add((module, target))

    nodes = [
        {
            "id": module,
            "path": path.relative_to(root).as_posix(),
            "is_test": (
                path.name.startswith("test_")
                or path.name.endswith("_test.py")
            ),
        }
        for module, path in sorted(module_paths.items())
    ]

    edge_list = [
        {
            "source": source,
            "target": target,
            "relationship": "imports",
        }
        for source, target in sorted(edges)
    ]

    return {
        "analysis_type": "static_dependency_graph",
        "execution_performed": False,
        "node_count": len(nodes),
        "edge_count": len(edge_list),
        "nodes": nodes,
        "edges": edge_list,
        "skipped_files": skipped,
        "limitations": [
            "Dynamic imports are not resolved",
            "Package roots and src layouts are approximated",
            "Third-party dependencies are not included as graph nodes",
            "The graph does not prove runtime execution relationships",
        ],
    }
