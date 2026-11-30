import csv
import re
from pathlib import Path

ROOT = Path(".")
OUTPUT = Path("results/audit/dummy_data_audit.csv")

EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".json",
    ".csv",
}

EXCLUDED = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    "coverage",
    "results",
    "data",
}

PATTERNS = {
    "dummy": r"\bdummy\b",
    "mock": r"\bmock(?:ed|ing)?\b",
    "fake": r"\bfake\b",
    "sample": r"\bsample\b",
    "synthetic": r"\bsynthetic\b",
    "placeholder": r"\bplaceholder\b",
    "hardcoded": r"\bhardcoded\b",
    "random_generation": r"\brandom\.(?:random|uniform|randint|choice)\s*\(",
    "numpy_random": r"\b(?:np|numpy)\.random\.",
    "faker_library": r"\bFaker\s*\(",
    "duration_fallback": r"""["']duration["']\s*:\s*10(?:\.0)?\b""",
    "risk_fallback": r"""["']risk["']\s*:\s*0\.5\b""",
    "mock_api": r"\b(?:mockData|mockResponse|fakeResponse|dummyData)\b",
    "demo_data": r"\b(?:demoData|sampleData|dummyData)\b",
}

records = []

for path in ROOT.rglob("*"):
    if not path.is_file():
        continue

    if any(part in EXCLUDED for part in path.parts):
        continue

    if path.suffix.lower() not in EXTENSIONS:
        continue

    try:
        content = path.read_text(encoding="utf-8-sig")
    except (UnicodeError, OSError):
        continue

    for number, line in enumerate(content.splitlines(), 1):
        for category, pattern in PATTERNS.items():
            if re.search(pattern, line, re.IGNORECASE):
                records.append(
                    {
                        "file": str(path),
                        "line": number,
                        "category": category,
                        "content": line.strip()[:300],
                    }
                )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open(
    "w",
    newline="",
    encoding="utf-8",
) as handle:
    writer = csv.DictWriter(
        handle,
        fieldnames=[
            "file",
            "line",
            "category",
            "content",
        ],
    )
    writer.writeheader()
    writer.writerows(records)

print("\nQUANTCI DATA AUTHENTICITY AUDIT")
print("=" * 60)

print("Potential issues found:", len(records))

for record in records[:100]:
    print(
        f"\n{record['file']}:{record['line']}",
        f"[{record['category']}]",
        record["content"],
    )

if len(records) > 100:
    print(
        "\nAdditional findings:",
        len(records) - 100,
    )

print("\nAudit report:", OUTPUT)
print("\nAUDIT COMPLETE")
