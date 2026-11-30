import math
from collections import defaultdict

from backend.app.history.ranking_metrics import validate_predictions


def expected_detected_at_budget(predictions, fraction):
    validate_predictions(predictions)

    if not 0 < fraction <= 1:
        raise ValueError("Fraction must be between 0 and 1")

    count = max(1, math.ceil(len(predictions) * fraction))

    ranked = sorted(
        predictions,
        key=lambda item: item[0],
        reverse=True,
    )

    selected = 0
    detected = 0.0
    index = 0

    while index < len(ranked) and selected < count:
        score = ranked[index][0]
        end = index

        while end < len(ranked) and ranked[end][0] == score:
            end += 1

        group_size = end - index
        group_failures = sum(
            label for _, label in ranked[index:end]
        )

        remaining = count - selected
        take = min(remaining, group_size)

        detected += group_failures * take / group_size

        selected += take
        index = end

    return {
        "selected": count,
        "expected_detected_failures": detected,
        "total_failures": sum(label for _, label in predictions),
    }


def evaluate_per_run_budget(records, fractions=(0.10, 0.20, 0.50)):
    groups = defaultdict(list)

    for run_id, score, failed in records:
        groups[run_id].append((score, failed))

    total_failures = sum(
        failed
        for _, _, failed in records
    )

    results = {}

    for fraction in fractions:
        selected = 0
        detected = 0.0

        for predictions in groups.values():
            result = expected_detected_at_budget(
                predictions,
                fraction,
            )

            selected += result["selected"]
            detected += result["expected_detected_failures"]

        results[str(fraction)] = {
            "selected_tests": selected,
            "expected_detected_failures": detected,
            "total_failures": total_failures,
            "expected_recall": (
                detected / total_failures
                if total_failures else None
            ),
            "run_count": len(groups),
        }

    return results
