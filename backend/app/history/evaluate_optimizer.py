import argparse
import json
import math
import sqlite3
from collections import defaultdict
from pathlib import Path

from backend.app.history.ml_baseline import (
    load_partition,
    train_model,
)
from backend.app.history.test_optimizer import (
    TestCandidate,
    optimize_tests,
)


def build_duration_history(training_rows):
    durations = defaultdict(list)
    all_durations = []

    for run_id, test_id, failed, observed_at, duration in training_rows:
        if duration is None:
            continue

        value = float(duration)

        if math.isfinite(value) and value > 0:
            durations[test_id].append(value)
            all_durations.append(value)

    if not all_durations:
        raise ValueError("No valid training durations available")

    all_durations.sort()
    fallback = all_durations[len(all_durations) // 2]

    estimates = {
        test_id: sum(values) / len(values)
        for test_id, values in durations.items()
    }

    return estimates, fallback


def evaluate_repository(repository, training, validation, fractions):
    model, baseline = train_model(repository, training)
    estimates, fallback = build_duration_history(training)

    groups = defaultdict(list)

    for run_id, test_id, failed, observed_at, duration in validation:
        groups[run_id].append((test_id, failed, duration))

    results = {}

    for name, predictor in (
        ("ml", model),
        ("historical_baseline", baseline),
    ):
        budgets = {
            str(fraction): {
                "runs": 0,
                "selected_tests": 0,
                "total_tests": 0,
                "detected_failures": 0,
                "total_failures": 0,
                "estimated_selected_seconds": 0.0,
                "estimated_full_seconds": 0.0,
            }
            for fraction in fractions
        }

        for run_id, rows in groups.items():
            candidates = []

            for test_id, failed, duration in rows:
                candidates.append(
                    TestCandidate(
                        test_id=test_id,
                        risk_score=predictor.predict(repository, test_id),
                        estimated_duration=estimates.get(test_id, fallback),
                    )
                )

            full_duration = sum(
                candidate.estimated_duration
                for candidate in candidates
            )

            labels = {
                test_id: failed
                for test_id, failed, duration in rows
            }

            for fraction in fractions:
                budget = full_duration * fraction
                selected = optimize_tests(candidates, budget)
                result = budgets[str(fraction)]

                result["runs"] += 1
                result["selected_tests"] += selected["selected_count"]
                result["total_tests"] += len(candidates)
                result["detected_failures"] += sum(
                    labels[test_id]
                    for test_id in selected["selected_tests"]
                )
                result["total_failures"] += sum(
                    failed for test_id, failed, duration in rows
                )
                result["estimated_selected_seconds"] += (
                    selected["estimated_duration_seconds"]
                )
                result["estimated_full_seconds"] += full_duration

        for result in budgets.values():
            total_failures = result["total_failures"]
            total_tests = result["total_tests"]
            full_seconds = result["estimated_full_seconds"]

            result["failure_recall"] = (
                result["detected_failures"] / total_failures
                if total_failures else None
            )

            result["test_selection_rate"] = (
                result["selected_tests"] / total_tests
                if total_tests else None
            )

            result["estimated_runtime_reduction"] = (
                1 - result["estimated_selected_seconds"] / full_seconds
                if full_seconds else None
            )

        results[name] = budgets

    return {
        "training_executions": len(training),
        "validation_executions": len(validation),
        "validation_failures": sum(row[2] for row in validation),
        "duration_fallback_seconds": fallback,
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    manifest = json.loads(
        Path(args.manifest).read_text(encoding="utf-8")
    )

    if manifest.get("schema_version") != "1.1":
        raise ValueError("Unsupported manifest")

    report = {
        "schema_version": "1.0",
        "evaluation_mode": "training_duration_validation_outcomes",
        "test_partition_evaluated": False,
        "budget_fractions": [0.10, 0.20, 0.50],
        "repositories": {},
    }

    with sqlite3.connect(args.database) as connection:
        for repository, partitions in manifest["repositories"].items():
            training = load_partition(
                connection,
                repository,
                partitions["train"]["commit_shas"],
            )

            validation = load_partition(
                connection,
                repository,
                partitions["validation"]["commit_shas"],
            )

            report["repositories"][repository] = evaluate_repository(
                repository,
                training,
                validation,
                (0.10, 0.20, 0.50),
            )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
