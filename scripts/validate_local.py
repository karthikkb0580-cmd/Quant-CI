import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(
        description="Repeatable QuantCI checks without hosted production requests"
    )
    parser.add_argument(
        "--scope", choices=["all", "backend", "frontend"], default="all"
    )
    parser.add_argument("--postgres", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    commands = []
    if args.scope in {"all", "backend"}:
        commands.append(
            (
                ROOT,
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "backend/tests",
                    "tests",
                    "--ignore=tests/production",
                    "-q",
                    "--tb=short",
                    *(["--postgres"] if args.postgres else []),
                ],
            )
        )
    if args.scope in {"all", "frontend"}:
        npm = shutil.which("npm")
        if not npm:
            parser.error("npm is required for frontend checks")
        for task in ["lint", "format:check", "test", "build"]:
            commands.append((ROOT / "frontend", [npm, "run", task]))
    for directory, command in commands:
        print(f"[{directory.name}] {' '.join(command)}", flush=True)
        if not args.dry_run:
            result = subprocess.run(command, cwd=directory, check=False)
            if result.returncode:
                raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
