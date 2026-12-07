
import ast
import json
import re
import subprocess
import tokenize
from collections import Counter
from dataclasses import asdict, dataclass
from io import BytesIO
from pathlib import Path


MAX_FILE_BYTES = 500_000
MAX_FILES = 5_000
MAX_TOTAL_BYTES = 30_000_000

SQL_PATTERN = re.compile(
    r"\b(SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE)\b",
    re.IGNORECASE,
)

SECRET_NAMES = re.compile(
    r"password|passwd|api_key|secret_key|access_token|private_key",
    re.IGNORECASE,
)

BUSINESS_PATTERNS = {
    "payment": {"payment", "payments", "stripe", "razorpay", "billing", "checkout"},
    "authentication": {"auth", "authentication", "jwt", "oauth", "login"},
    "authorization": {"authorization", "permissions", "rbac"},
    "database": {"database", "sqlalchemy", "migration", "migrations"},
    "privacy": {"privacy", "personal_data", "encryption"},
}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    file: str
    line: int
    severity: str
    confidence: str
    category: str
    message: str
    recommendation: str


def qualified_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        parent = qualified_name(node.value)
        return f"{parent}.{node.attr}"

    return ""


def dynamic_string(node):
    if isinstance(node, ast.JoinedStr):
        return any(
            isinstance(value, ast.FormattedValue)
            for value in node.values
        )

    if isinstance(node, ast.BinOp):
        return isinstance(node.op, (ast.Add, ast.Mod))

    if isinstance(node, ast.Call):
        return qualified_name(node.func).endswith(".format")

    return False


def contains_sql(node):
    return any(
        isinstance(child, ast.Constant)
        and isinstance(child.value, str)
        and SQL_PATTERN.search(child.value)
        for child in ast.walk(node)
    )


class CodeAnalyzer(ast.NodeVisitor):
    def __init__(self, filename):
        self.filename = filename
        self.findings = []
        self.aliases = {}

    def add(
        self,
        node,
        rule_id,
        severity,
        confidence,
        category,
        message,
        recommendation,
    ):
        self.findings.append(
            Finding(
                rule_id=rule_id,
                file=self.filename,
                line=getattr(node, "lineno", 1),
                severity=severity,
                confidence=confidence,
                category=category,
                message=message,
                recommendation=recommendation,
            )
        )

    def resolve(self, name):
        first, separator, rest = name.partition(".")
        resolved = self.aliases.get(first, first)
        return resolved + separator + rest

    def visit_Import(self, node):
        for alias in node.names:
            local = alias.asname or alias.name.split(".")[0]
            self.aliases[local] = (
                alias.name if alias.asname else local
            )

        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module and node.level == 0:
            for alias in node.names:
                local = alias.asname or alias.name
                self.aliases[local] = (
                    f"{node.module}.{alias.name}"
                )

        self.generic_visit(node)

    def visit_Call(self, node):
        name = self.resolve(qualified_name(node.func))

        if name in {"eval", "exec", "builtins.eval", "builtins.exec"}:
            self.add(
                node,
                "QC001",
                "HIGH",
                "MEDIUM",
                "code_execution",
                "Dynamic Python code execution detected.",
                "Avoid executing untrusted input as Python code.",
            )

        if name == "os.system":
            self.add(
                node,
                "QC002",
                "HIGH",
                "MEDIUM",
                "command_execution",
                "Shell command execution detected.",
                "Use subprocess with an explicit argument list.",
            )

        if name.startswith("subprocess."):
            shell_enabled = any(
                keyword.arg == "shell"
                and isinstance(keyword.value, ast.Constant)
                and keyword.value.value is True
                for keyword in node.keywords
            )

            if shell_enabled:
                self.add(
                    node,
                    "QC003",
                    "HIGH",
                    "HIGH",
                    "command_execution",
                    "Subprocess explicitly enables shell execution.",
                    "Disable shell execution where possible.",
                )

        if name in {"pickle.load", "pickle.loads"}:
            self.add(
                node,
                "QC004",
                "HIGH",
                "MEDIUM",
                "deserialization",
                "Potentially unsafe pickle deserialization.",
                "Never deserialize untrusted pickle data.",
            )

        if name.endswith(".execute") and node.args:
            argument = node.args[0]

            if dynamic_string(argument):
                self.add(
                    node,
                    "QC005",
                    "HIGH",
                    "MEDIUM",
                    "sql_injection",
                    "Dynamically constructed execution argument.",
                    "Review the call and use parameterized queries for SQL.",
                )

        self.generic_visit(node)

    def visit_Assign(self, node):
        for target in node.targets:
            name = qualified_name(target)

            if (
                SECRET_NAMES.search(name)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
                and len(node.value.value.strip()) >= 8
            ):
                self.add(
                    node,
                    "QC006",
                    "HIGH",
                    "MEDIUM",
                    "secret_exposure",
                    "Possible hardcoded credential.",
                    "Use environment variables or a secret manager.",
                )

        if dynamic_string(node.value) and contains_sql(node.value):
            self.add(
                node,
                "QC007",
                "HIGH",
                "MEDIUM",
                "sql_injection",
                "Potential dynamic SQL construction.",
                "Use parameterized SQL instead of string interpolation.",
            )

        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        if node.type is None:
            self.add(
                node,
                "QC008",
                "MEDIUM",
                "HIGH",
                "error_handling",
                "Bare exception handler detected.",
                "Catch specific exceptions and handle failures explicitly.",
            )

        self.generic_visit(node)


def classify_business(filename, tree):
    signals = set(
        re.findall(r"[a-z0-9_]+", filename.lower())
    )

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                signals.update(alias.name.lower().split("."))

        elif isinstance(node, ast.ImportFrom) and node.module:
            signals.update(node.module.lower().split("."))

    return sorted(
        category
        for category, patterns in BUSINESS_PATTERNS.items()
        if signals.intersection(patterns)
    )


def scan_source(filename, source):
    tree = ast.parse(source, filename=filename)

    analyzer = CodeAnalyzer(filename)
    analyzer.visit(tree)

    categories = classify_business(filename, tree)

    return {
        "file": filename,
        "business_categories": categories,
        "potentially_business_critical": bool(categories),
        "findings": [
            asdict(finding)
            for finding in analyzer.findings
        ],
    }


def git_root(path):
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=path,
        capture_output=True,
        check=True,
        text=True,
        timeout=30,
    )

    return Path(result.stdout.strip()).resolve()


def discover_files(root):
    result = subprocess.run(
        [
            "git",
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
        ],
        cwd=root,
        capture_output=True,
        check=True,
        timeout=30,
    )

    return sorted(
        {
            name
            for name in result.stdout.decode(
                "utf-8", errors="surrogateescape"
            ).split("\0")
            if name.endswith(".py")
        }
    )


def scan_repository(path):
    root = git_root(path)
    files = discover_files(root)

    reports = []
    errors = []
    total_bytes = 0

    if not files:
        errors.append("No eligible Python files discovered.")

    if len(files) > MAX_FILES:
        errors.append("Repository exceeds the scan file limit.")

    for filename in files[:MAX_FILES]:
        try:
            target = root / filename
            resolved = target.resolve(strict=True)

            if (
                target.is_symlink()
                or not resolved.is_relative_to(root)
                or not resolved.is_file()
            ):
                errors.append(f"Unsupported path: {filename}")
                continue

            with resolved.open("rb") as stream:
                raw = stream.read(MAX_FILE_BYTES + 1)

            if len(raw) > MAX_FILE_BYTES:
                errors.append(f"File exceeds size limit: {filename}")
                continue

            total_bytes += len(raw)

            if total_bytes > MAX_TOTAL_BYTES:
                errors.append("Repository scan byte limit reached.")
                break

            encoding, _ = tokenize.detect_encoding(
                BytesIO(raw).readline
            )

            source = raw.decode(encoding)
            reports.append(scan_source(filename, source))

        except (
            OSError,
            SyntaxError,
            UnicodeError,
            ValueError,
            RecursionError,
        ) as exc:
            errors.append(
                f"{filename}: {type(exc).__name__}"
            )

    findings = [
        finding
        for report in reports
        for finding in report["findings"]
    ]

    counts = Counter(
        finding["severity"]
        for finding in findings
    )

    complete = not errors

    requires_full_suite = (
        not complete
        or any(
            finding["severity"] in {"CRITICAL", "HIGH"}
            for finding in findings
        )
    )

    return {
        "scanner": "quantci-ast-v1",
        "scope": "discovered_python_files",
        "scan_complete": complete,
        "files_discovered": len(files),
        "files_scanned": len(reports),
        "total_findings": len(findings),
        "severity_counts": {
            severity: counts.get(severity, 0)
            for severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
        },
        "requires_full_suite": requires_full_suite,
        "critical_files": [
            report["file"]
            for report in reports
            if report["potentially_business_critical"]
        ],
        "findings": findings,
        "files": reports,
        "errors": errors,
    }


def write_report(report, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    destination.write_text(
        json.dumps(report, indent=2, ensure_ascii=True),
        encoding="utf-8",
    )


def main():
    report = scan_repository(Path.cwd())

    write_report(
        report,
        Path(".quantci/code_findings.json"),
    )

    print(
        json.dumps(
            {
                "files_scanned": report["files_scanned"],
                "severity_counts": report["severity_counts"],
                "requires_full_suite": report["requires_full_suite"],
                "scan_complete": report["scan_complete"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()