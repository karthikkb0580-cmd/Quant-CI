import json
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    source = json.loads(
        (root / "results/evaluation/heldout_summary_v2.json").read_text(
            encoding="utf-8"
        )
    )
    bundled = json.loads(
        (root / "frontend/src/data/heldout_summary_v2.json").read_text(encoding="utf-8")
    )
    if source != bundled:
        raise SystemExit(
            "Frontend evaluation snapshot is stale; copy the verified heldout_summary_v2.json into frontend/src/data before building"
        )
    print("Frontend evaluation snapshot matches the verified report.")


if __name__ == "__main__":
    main()
