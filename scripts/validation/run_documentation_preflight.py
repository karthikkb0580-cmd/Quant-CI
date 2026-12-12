import argparse
import json
import os
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("root", type=Path)
    parser.add_argument("base")
    parser.add_argument("head")

    args = parser.parse_args()

    trusted_source = Path(__file__).resolve().parents[2]
    target = args.root.resolve()

    if not sys.flags.isolated:
        parser.error("Run the preflight using Python isolated mode: -I")

    if (
        target == trusted_source
        or target.is_relative_to(trusted_source)
        or trusted_source.is_relative_to(target)
    ):
        parser.error("Analyzer and target must be in separate directories")

    os.chdir(trusted_source)

    sys.path.insert(0, str(trusted_source))

    from backend.app.intelligence.documentation_preflight import (
        documentation_preflight,
        parse_policy,
    )
    from backend.app.intelligence.unified_evidence import decode_evidence

    for key in tuple(os.environ):
        if key.startswith("GIT_") or key in {
            "QUANTCI_API_TOKEN",
            "GH_TOKEN",
            "GITHUB_TOKEN",
        }:
            os.environ.pop(key, None)

    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
    os.environ["GIT_TERMINAL_PROMPT"] = "0"

    raw = sys.stdin.buffer.read(40_001)

    try:
        if len(raw) > 40_000:
            raise ValueError("Policy exceeds limit")

        policy = parse_policy(decode_evidence(raw))

    except ValueError, TypeError, RecursionError:
        policy = None

    result = documentation_preflight(
        target,
        args.base,
        args.head,
        policy,
    )

    print(json.dumps(result.to_dict(), sort_keys=True))


if __name__ == "__main__":
    main()
