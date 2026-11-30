import csv
import json
import math
import random
import sqlite3
from collections import defaultdict
from pathlib import Path

DATABASE = Path("data/processed/history/quantci_history.sqlite3")
MANIFEST = Path("results/history/chronological_split_v2.json")
OUTPUT = Path("results/evaluation/heldout_comparison_v2.csv")
SUMMARY = Path("results/evaluation/heldout_summary_v2.json")

BUDGET_FRACTIONS = (0.05, 0.10, 0.25, 0.50, 1.00)
METHODS = ("quantci", "shortest_first", "random")
RANDOM_SEED = 42


def load_training_statistics(connection, repository, commits):
    placeholders = ",".join("?" for _ in commits)

    query = f"""
        SELECT
            test_id,
            COUNT(*) AS executions,
            SUM(failed) AS failures,
            AVG(
                CASE
                    WHEN duration_seconds > 0
                    THEN duration_seconds
                    ELSE NULL
                END
            ) AS mean_duration
        FROM ci_executions
        WHERE project = ?
          AND commit_sha IN ({placeholders})
        GROUP BY test_id
    """

    rows = connection.execute(
        query,
        [repository, *commits],
    ).fetchall()

    duration_rows = connection.execute(
        f"""
        SELECT duration_seconds
        FROM ci_executions
        WHERE project = ?
          AND commit_sha IN ({placeholders})
          AND duration_seconds > 0
        ORDER BY duration_seconds
        """,
        [repository, *commits],
    ).fetchall()

    durations = [float(row[0]) for row in duration_rows]

    if not durations:
        raise ValueError(
            f"No positive training durations for {repository}"
        )

    middle = len(durations) // 2

    training_median = (
        durations[middle]
        if len(durations) % 2
        else (durations[middle - 1] + durations[middle]) / 2
    )

    statistics = {}

    for test_id, executions, failures, duration in rows:
        statistics[test_id] = {
            "risk": (failures + 1) / (executions + 2),
            "duration": duration if duration and duration > 0 else training_median,
        }

    return statistics, training_median


def load_heldout_groups(connection, repository, commits):
    placeholders = ",".join("?" for _ in commits)

    query = f"""
        SELECT
            run_id,
            commit_sha,
            test_id,
            MAX(failed) AS failed
        FROM ci_executions
        WHERE project = ?
          AND commit_sha IN ({placeholders})
        GROUP BY run_id, commit_sha, test_id
        ORDER BY commit_sha, run_id, test_id
    """

    rows = connection.execute(
        query,
        [repository, *commits],
    ).fetchall()

    groups = defaultdict(list)

    for run_id, commit_sha, test_id, failed in rows:
        groups[(commit_sha, run_id)].append(
            {
                "test_id": test_id,
                "failed": int(failed),
            }
        )

    return groups


def rank_candidates(candidates, method, seed):
    if method == "quantci":
        return sorted(
            candidates,
            key=lambda item: (
                -(item["risk"] / item["duration"]),
                -item["risk"],
                item["test_id"],
            ),
        )

    if method == "shortest_first":
        return sorted(
            candidates,
            key=lambda item: (
                item["duration"],
                item["test_id"],
            ),
        )

    if method == "random":
        shuffled = list(candidates)
        random.Random(seed).shuffle(shuffled)
        return shuffled

    raise ValueError(method)


def select_candidates(candidates, budget):
    selected = []
    durations = []

    for candidate in candidates:
        proposed = math.fsum(
            [*durations, candidate["duration"]]
        )

        tolerance = 8 * max(
            math.ulp(budget),
            math.ulp(proposed),
        )

        if proposed <= budget + tolerance:
            selected.append(candidate)
            durations.append(candidate["duration"])

    return selected, math.fsum(durations)


def evaluate_group(candidates, method, fraction, seed):
    total_duration = math.fsum(
        item["duration"]
        for item in candidates
    )

    budget = total_duration * fraction

    ranked = rank_candidates(candidates, method, seed)

    selected, selected_duration = select_candidates(
        ranked,
        budget,
    )

    total_failures = sum(
        item["failed"]
        for item in candidates
    )

    detected_failures = sum(
        item["failed"]
        for item in selected
    )

    return {
        "candidate_count": len(candidates),
        "selected_count": len(selected),
        "total_failures": total_failures,
        "detected_failures": detected_failures,
        "estimated_full_duration": total_duration,
        "estimated_selected_duration": selected_duration,
    }


def main():
    manifest = json.loads(
        MANIFEST.read_text(encoding="utf-8-sig")
    )

    connection = sqlite3.connect(DATABASE)

    results = []
    summary = {}

    for repository, partitions in manifest["repositories"].items():
        training_commits = partitions["train"]["commit_shas"]
        heldout_commits = partitions["test"]["commit_shas"]

        assert not set(training_commits) & set(heldout_commits)

        statistics, training_median = load_training_statistics(
            connection,
            repository,
            training_commits,
        )

        groups = load_heldout_groups(
            connection,
            repository,
            heldout_commits,
        )

        print(
            repository,
            "training_tests:",
            len(statistics),
            "heldout_groups:",
            len(groups),
        )

        for fraction in BUDGET_FRACTIONS:
            for method in METHODS:
                aggregate = defaultdict(float)

                for group_index, (group_key, tests) in enumerate(
                    sorted(groups.items())
                ):
                    candidates = []

                    for item in tests:
                        historical = statistics.get(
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

                    metrics = evaluate_group(
                        candidates,
                        method,
                        fraction,
                        RANDOM_SEED + group_index,
                    )

                    for key, value in metrics.items():
                        aggregate[key] += value

                total_failures = int(aggregate["total_failures"])
                detected = int(aggregate["detected_failures"])

                full_duration = aggregate["estimated_full_duration"]
                selected_duration = aggregate["estimated_selected_duration"]

                record = {
                    "repository": repository,
                    "method": method,
                    "budget_fraction": fraction,
                    "heldout_groups": len(groups),
                    "candidate_count": int(aggregate["candidate_count"]),
                    "selected_count": int(aggregate["selected_count"]),
                    "selection_rate": (
                        aggregate["selected_count"]
                        / aggregate["candidate_count"]
                        if aggregate["candidate_count"]
                        else 0.0
                    ),
                    "total_failures": total_failures,
                    "detected_failures": detected,
                    "failure_recall": (
                        detected / total_failures
                        if total_failures
                        else None
                    ),
                    "estimated_runtime_reduction": (
                        1 - selected_duration / full_duration
                        if full_duration
                        else 0.0
                    ),
                }

                results.append(record)

                print(
                    repository,
                    method,
                    f"budget={fraction:.0%}",
                    f"recall={record['failure_recall']}",
                    f"selected={record['selected_count']}",
                )

    connection.close()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(results[0]),
        )
        writer.writeheader()
        writer.writerows(results)

    summary = {
        "evaluation": "heldout_chronological",
        "risk_source": "training_only_laplace_smoothed_history",
        "duration_source": "training_only_mean_or_10s_fallback",
        "candidate_source": "observed_heldout_execution_groups",
        "random_seed": RANDOM_SEED,
        "results": results,
    }

    SUMMARY.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    assert len(results) == (
        len(manifest["repositories"])
        * len(BUDGET_FRACTIONS)
        * len(METHODS)
    )

    print("\nRESULT ROWS:", len(results))
    print("CSV:", OUTPUT)
    print("JSON:", SUMMARY)
    print("PHASE 3.5 COMPLETE")


if __name__ == "__main__":
    main()
