import csv
import json
import sqlite3
import statistics
from collections import defaultdict
from pathlib import Path

from heldout_comparison import (
    DATABASE,
    MANIFEST,
    BUDGET_FRACTIONS,
    load_training_statistics,
    load_heldout_groups,
    evaluate_group,
)

OUTPUT_DIRECTORY = Path("results/evaluation")
CSV_OUTPUT = OUTPUT_DIRECTORY / "random_multiseed_v2.csv"
JSON_OUTPUT = OUTPUT_DIRECTORY / "random_multiseed_summary_v2.json"

SEEDS = range(42, 72)


def main():
    if CSV_OUTPUT.exists() or JSON_OUTPUT.exists():
        raise FileExistsError(
            "V2 random evaluation already exists"
        )

    manifest = json.loads(
        MANIFEST.read_text(encoding="utf-8-sig")
    )

    results = []
    summary = []

    with sqlite3.connect(DATABASE) as connection:
        for repository, partitions in manifest["repositories"].items():
            training_commits = partitions["train"]["commit_shas"]
            heldout_commits = partitions["test"]["commit_shas"]

            if set(training_commits) & set(heldout_commits):
                raise AssertionError(
                    f"Training/test overlap in {repository}"
                )

            statistics_by_test, training_median = load_training_statistics(
                connection,
                repository,
                training_commits,
            )

            groups = load_heldout_groups(
                connection,
                repository,
                heldout_commits,
            )

            prepared_groups = []

            for _, tests in sorted(groups.items()):
                candidates = []

                for item in tests:
                    historical = statistics_by_test.get(
                        item["test_id"],
                        {
                            "risk": 0.5,
                            "duration": training_median,
                        },
                    )

                    candidates.append(
                        {
                            "test_id": item["test_id"],
                            "failed": item["failed"],
                            "risk": historical["risk"],
                            "duration": historical["duration"],
                        }
                    )

                prepared_groups.append(candidates)

            for fraction in BUDGET_FRACTIONS:
                fraction_rows = []

                for seed in SEEDS:
                    aggregate = defaultdict(float)

                    for group_index, candidates in enumerate(prepared_groups):
                        metrics = evaluate_group(
                            candidates,
                            "random",
                            fraction,
                            seed + group_index,
                        )

                        for key, value in metrics.items():
                            aggregate[key] += value

                    total_failures = int(aggregate["total_failures"])
                    detected_failures = int(aggregate["detected_failures"])
                    selected_count = int(aggregate["selected_count"])
                    candidate_count = int(aggregate["candidate_count"])

                    if total_failures <= 0:
                        raise ValueError(
                            f"No held-out failures in {repository}"
                        )

                    row = {
                        "repository": repository,
                        "seed": seed,
                        "budget_fraction": fraction,
                        "detected_failures": detected_failures,
                        "total_failures": total_failures,
                        "failure_recall": detected_failures / total_failures,
                        "selected_count": selected_count,
                        "candidate_count": candidate_count,
                        "selection_rate": selected_count / candidate_count,
                    }

                    results.append(row)
                    fraction_rows.append(row)

                recalls = [
                    row["failure_recall"]
                    for row in fraction_rows
                ]

                summary_row = {
                    "repository": repository,
                    "budget_fraction": fraction,
                    "seeds": len(recalls),
                    "mean_recall": statistics.mean(recalls),
                    "std_recall": statistics.pstdev(recalls),
                    "min_recall": min(recalls),
                    "max_recall": max(recalls),
                }

                summary.append(summary_row)

                print(
                    repository,
                    f"budget={fraction:.0%}",
                    f"mean_recall={summary_row['mean_recall']:.4f}",
                    f"std={summary_row['std_recall']:.4f}",
                )

    if len(results) != 300:
        raise AssertionError(
            f"Expected 300 rows, found {len(results)}"
        )

    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)

    with CSV_OUTPUT.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0].keys()),
        )

        writer.writeheader()
        writer.writerows(results)

    JSON_OUTPUT.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    print("\nRESULT ROWS:", len(results))
    print("CSV:", CSV_OUTPUT)
    print("JSON:", JSON_OUTPUT)
    print("PHASE 3.8.12 COMPLETE")


if __name__ == "__main__":
    main()
