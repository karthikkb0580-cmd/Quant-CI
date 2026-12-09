import ast
import os
from collections import defaultdict
from pathlib import Path, PurePosixPath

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
MAX_SOURCE_BYTES = 2_000_000


def _module_name(relative, source_root):
    relative_path = PurePosixPath(relative)

    if source_root:
        try:
            relative_path = relative_path.relative_to(source_root)
        except ValueError:
            return None

    if relative_path.suffix != ".py":
        return None

    parts = list(relative_path.with_suffix("").parts)

    if parts[-1] == "__init__":
        parts.pop()

    return ".".join(parts) if parts else None


def _discover_source_roots(paths):
    roots = {""}

    for relative in paths:
        parts = PurePosixPath(relative).parts

        if len(parts) >= 3 and parts[0] == "src":
            roots.add("src")

    return sorted(roots, key=lambda item: (len(item), item))


def _iter_files(root):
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
            if name not in EXCLUDED and not (current / name).is_symlink()
        )

        for filename in sorted(filenames):
            path = current / filename

            if path.is_symlink() or not path.is_file():
                continue

            count += 1

            if count > MAX_FILES:
                raise ValueError("Project exceeds analysis file limit")

            yield path


def _resolve_import(name, known_modules):
    parts = name.split(".")

    for length in range(len(parts), 0, -1):
        candidate = ".".join(parts[:length])

        if candidate in known_modules:
            return candidate

    return None


def _parse_imports(tree, module, is_package):
    imports = set()

    package = module.split(".") if module else []

    if not is_package and package:
        package.pop()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)

        elif isinstance(node, ast.ImportFrom):
            if node.level:
                keep = len(package) - node.level + 1

                if keep < 0:
                    continue

                prefix = package[:keep]
                suffix = node.module.split(".") if node.module else []

                base = ".".join(prefix + suffix)
            else:
                base = node.module or ""

            if base:
                imports.add(base)

            for alias in node.names:
                if alias.name != "*":
                    candidate = ".".join(part for part in (base, alias.name) if part)

                    if candidate:
                        imports.add(candidate)

    return imports


def build_module_graph_from_paths(
    paths,
    load_tree=None,
    *,
    load_imports=None,
):
    if (load_tree is None) == (load_imports is None):
        raise ValueError("Exactly one graph loader is required")

    source_roots = _discover_source_roots(paths)
    module_to_path = {}
    path_to_module = {}
    skipped = []

    for relative in sorted(paths):
        if not relative.endswith(".py"):
            continue

        candidates = []

        for source_root in source_roots:
            module = _module_name(relative, source_root)

            if module:
                candidates.append((source_root, module))

        if not candidates:
            skipped.append(
                {
                    "path": relative,
                    "reason": "module_name_unresolved",
                }
            )
            continue

        _, module = max(
            candidates,
            key=lambda item: len(item[0]),
        )

        if module in module_to_path:
            skipped.append(
                {
                    "path": relative,
                    "reason": "ambiguous_module_name",
                }
            )
            continue

        module_to_path[module] = relative
        path_to_module[relative] = module

    known_modules = set(module_to_path)
    dependencies = defaultdict(set)

    for module, relative in sorted(module_to_path.items()):
        is_package = PurePosixPath(relative).name == "__init__.py"

        try:
            if load_imports is not None:
                imports, reason = load_imports(
                    relative,
                    paths[relative],
                    module,
                    is_package,
                )
            else:
                tree, reason = load_tree(relative, paths[relative])

                imports = (
                    _parse_imports(tree, module, is_package)
                    if tree is not None
                    else None
                )

        except (
            SyntaxError,
            UnicodeError,
            OSError,
            ValueError,
            RecursionError,
            OverflowError,
        ):
            imports = None
            reason = "parse_failed"

        if imports is None:
            skipped.append(
                {
                    "path": relative,
                    "reason": reason or "parse_failed",
                }
            )
            continue

        for imported in imports:
            target = _resolve_import(imported, known_modules)

            if target and target != module:
                dependencies[module].add(target)

    return {
        "paths": paths,
        "module_to_path": module_to_path,
        "path_to_module": path_to_module,
        "dependencies": dependencies,
        "skipped": skipped,
        "source_roots": source_roots,
    }


def _load_working_tree(_relative, path):
    if path.stat().st_size > MAX_SOURCE_BYTES:
        return None, "file_too_large"

    return ast.parse(path.read_text(encoding="utf-8")), None


def build_module_graph(root):
    root = Path(root).resolve()

    if not root.is_dir():
        raise ValueError("Project directory does not exist")

    paths = {path.relative_to(root).as_posix(): path for path in _iter_files(root)}

    return build_module_graph_from_paths(
        paths,
        _load_working_tree,
    )
