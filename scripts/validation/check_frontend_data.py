from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    forbidden = (
        "heldout_summary",
        "data/evaluation",
        "ActiveMQ",
        "HBase",
        "706,691",
        "QuantCI 2.0",
    )
    violations = []
    for path in (root / "frontend/src").rglob("*"):
        if path.suffix not in (".js", ".jsx", ".json") or ".test." in path.name:
            continue
        source = path.read_text(encoding="utf-8")
        if any(value in source for value in forbidden):
            violations.append(str(path.relative_to(root)))
    if violations:
        raise SystemExit(
            "Production UI contains research snapshots: " + ", ".join(violations)
        )
    print("Production UI is independent of precomputed research snapshots.")


if __name__ == "__main__":
    main()
