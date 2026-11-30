import argparse
import json
import sqlite3
from collections import defaultdict
from pathlib import Path


def find_valid_boundaries(commits, train_ratio, validation_ratio, min_partition_commits=1):
    count = len(commits)

    if count < 3:
        raise ValueError("At least three commits are required")

    valid = []

    for index in range(1, count):
        left_max = max(
            item["latest_observed_at"]
            for item in commits[:index]
        )

        right_min = min(
            item["earliest_observed_at"]
            for item in commits[index:]
        )

        if left_max < right_min:
            valid.append(index)

    target_train = count * train_ratio
    target_validation = count * (train_ratio + validation_ratio)

    candidates = [
        (train_end, validation_end)
        for train_end in valid
        for validation_end in valid
        if (
            train_end < validation_end
            and train_end >= min_partition_commits
            and validation_end - train_end >= min_partition_commits
            and count - validation_end >= min_partition_commits
        )
    ]

    if not candidates:
        raise ValueError(
            "No strictly chronological three-way split exists"
        )

    return min(
        candidates,
        key=lambda pair: (
            abs(pair[0] - target_train)
            + abs(pair[1] - target_validation),
            abs(pair[0] - target_train),
            pair,
        ),
    )


def create_chronological_split(
    database,
    output,
    train_ratio=0.70,
    validation_ratio=0.15,
):
    if not 0 < train_ratio < 1:
        raise ValueError("Invalid training ratio")

    if not 0 < validation_ratio < 1:
        raise ValueError("Invalid validation ratio")

    if train_ratio + validation_ratio >= 1:
        raise ValueError(
            "Training and validation ratios must sum to less than 1"
        )

    database = Path(database)
    output = Path(output)

    if not database.is_file():
        raise FileNotFoundError(database)

    with sqlite3.connect(database) as connection:
        rows = connection.execute("""
            SELECT
                project,
                commit_sha,
                MIN(observed_at),
                MAX(observed_at),
                COUNT(*),
                COUNT(DISTINCT run_id),
                SUM(failed)
            FROM ci_executions
            GROUP BY project, commit_sha
            ORDER BY project, MIN(observed_at), commit_sha
        """).fetchall()

    repositories = defaultdict(list)

    for row in rows:
        repositories[row[0]].append({
            "commit_sha": row[1],
            "earliest_observed_at": row[2],
            "latest_observed_at": row[3],
            "test_executions": row[4],
            "execution_groups": row[5],
            "failures": row[6],
        })

    result = {
        "schema_version": "1.1",
        "split_strategy": "strict_repository_commit_chronological",
        "train_ratio": train_ratio,
        "validation_ratio": validation_ratio,
        "test_ratio": 1 - train_ratio - validation_ratio,
        "repositories": {},
        "execution_performed": False,
    }

    for repository, commits in sorted(repositories.items()):
        minimum_commits = 10 if repository == "activemq" else 1

        train_end, validation_end = find_valid_boundaries(
            commits,
            train_ratio,
            validation_ratio,
            min_partition_commits=minimum_commits,
        )

        partitions = {
            "train": commits[:train_end],
            "validation": commits[train_end:validation_end],
            "test": commits[validation_end:],
        }

        repository_result = {}

        for name, selected in partitions.items():
            repository_result[name] = {
                "commit_count": len(selected),
                "test_executions": sum(
                    item["test_executions"]
                    for item in selected
                ),
                "execution_groups": sum(
                    item["execution_groups"]
                    for item in selected
                ),
                "failures": sum(
                    item["failures"]
                    for item in selected
                ),
                "earliest_observed_at": min(
                    item["earliest_observed_at"]
                    for item in selected
                ),
                "latest_observed_at": max(
                    item["latest_observed_at"]
                    for item in selected
                ),
                "commit_shas": [
                    item["commit_sha"]
                    for item in selected
                ],
            }

        train = repository_result["train"]
        validation = repository_result["validation"]
        test = repository_result["test"]

        if not (
            train["latest_observed_at"]
            < validation["earliest_observed_at"]
            and validation["latest_observed_at"]
            < test["earliest_observed_at"]
        ):
            raise ValueError(
                f"Temporal overlap detected in {repository}"
            )

        result["repositories"][repository] = repository_result

    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    return result


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--database", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--train-ratio", type=float, default=0.70)
    parser.add_argument("--validation-ratio", type=float, default=0.15)

    args = parser.parse_args()

    result = create_chronological_split(
        args.database,
        args.output,
        args.train_ratio,
        args.validation_ratio,
    )

    for repository, partitions in result["repositories"].items():
        print("\nREPOSITORY:", repository)

        for name, item in partitions.items():
            print(
                name,
                "commits=", item["commit_count"],
                "executions=", item["test_executions"],
                "failures=", item["failures"],
            )


if __name__ == "__main__":
    main()
