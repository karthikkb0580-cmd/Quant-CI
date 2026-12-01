def evaluate_selection(all_tests, selected_tests, outcomes):
    if not isinstance(all_tests, list):
        raise ValueError("all_tests must be a list")  # noqa: TRY004 -- Preserve the public validation contract.

    if not isinstance(selected_tests, list):
        raise ValueError("selected_tests must be a list")  # noqa: TRY004 -- Preserve the public validation contract.

    if not isinstance(outcomes, dict):
        raise ValueError("outcomes must be a dictionary")  # noqa: TRY004 -- Preserve the public validation contract.

    if not all_tests:
        raise ValueError("At least one test is required")

    if any(not isinstance(item, str) for item in all_tests):
        raise ValueError("Test identifiers must be strings")

    if any(not isinstance(item, str) for item in selected_tests):
        raise ValueError("Selected test identifiers must be strings")

    all_set = set(all_tests)
    selected_set = set(selected_tests)

    if len(all_set) != len(all_tests):
        raise ValueError("Duplicate test identifiers are not allowed")

    if len(selected_set) != len(selected_tests):
        raise ValueError("Duplicate selected identifiers are not allowed")

    if not selected_set.issubset(all_set):
        raise ValueError("Selected tests must belong to all_tests")

    if set(outcomes) != all_set:
        raise ValueError("Outcomes must contain exactly one label per test")

    valid_labels = {"passed", "failed"}

    if any(label not in valid_labels for label in outcomes.values()):
        raise ValueError("Outcomes must be passed or failed")

    failing = {test for test, label in outcomes.items() if label == "failed"}

    selected_failing = failing & selected_set
    missed = failing - selected_set

    total = len(all_set)
    selected = len(selected_set)

    failure_recall = len(selected_failing) / len(failing) if failing else None

    precision = len(selected_failing) / selected if selected else None

    return {
        "evaluation_type": "labeled_test_selection",
        "total_tests": total,
        "selected_tests": selected,
        "failing_tests": len(failing),
        "selected_failing_tests": len(selected_failing),
        "missed_failures": len(missed),
        "missed_failure_ids": sorted(missed),
        "selection_ratio": round(selected / total, 4),
        "reduction_ratio": round(1 - selected / total, 4),
        "failure_recall": (
            round(failure_recall, 4) if failure_recall is not None else None
        ),
        "precision": (round(precision, 4) if precision is not None else None),
        "safe_selection_on_supplied_labels": len(missed) == 0,
        "execution_performed": False,
        "limitations": [
            "Metrics apply only to supplied outcomes",
            "No tests are executed by this evaluator",
            "No generalization guarantee is implied",
        ],
    }
