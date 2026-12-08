import json
import sys
from pathlib import Path

from backend.app.api.repositories import build_source_analysis


def main():
    url = sys.argv[1]
    output = Path(sys.argv[2])

    report = build_source_analysis(url)

    output.write_text(
        json.dumps(report, ensure_ascii=False),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
