import ast
from pathlib import Path

DYNAMIC_CALLS = {
    "eval",
    "exec",
    "__import__",
    "importlib.import_module",
    "importlib.util.module_from_spec",
    "subprocess.Popen",
    "subprocess.run",
    "subprocess.call",
    "subprocess.check_call",
    "subprocess.check_output",
    "os.system",
    "os.popen",
}

MAX_FILE_BYTES = 2 * 1024 * 1024


def _call_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        parent = _call_name(node.value)
        if parent:
            return f"{parent}.{node.attr}"

    return None


def detect_dynamic_dependencies(path):
    path = Path(path)

    if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
        return {
            "dynamic": True,
            "signals": ["unreadable_or_oversized_test"],
        }

    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except (OSError, UnicodeError, SyntaxError):
        return {
            "dynamic": True,
            "signals": ["unparseable_test"],
        }

    signals = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _call_name(node.func)

            if name in DYNAMIC_CALLS:
                signals.add(name)

        if isinstance(node, ast.Constant) and isinstance(
            node.value, (str, bytes)
        ):
            value = node.value

            if isinstance(value, bytes):
                value = value.decode("utf-8", errors="ignore")

            if "import " in value and (
                "subprocess" in source
                or "exec(" in source
                or "eval(" in source
            ):
                signals.add("embedded_import_code")

    return {
        "dynamic": bool(signals),
        "signals": sorted(signals),
    }
