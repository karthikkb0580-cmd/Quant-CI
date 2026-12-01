import json
import sqlite3
from pathlib import Path

DATABASE = Path("data/processed/history/quantci_history.sqlite3")
OUTPUT = Path("results/history/boundary_analysis.json")


def analyze_repository(connection, repository):
    rows = connection.execute(
        """
        SELECT
            commit_sha,
            MIN(observed_at),
            MAX(observed_at),
            COUNT(*)
        FROM ci_executions
        WHERE project = ?
        GROUP BY commit_sha
        ORDER BY MIN(observed_at), commit_sha
        """,
        (repository,),
    ).fetchall()

    commits = [
        {
            "sha": row[0],
            "start": row[1],
            "end": row[2],
            "executions": row[3],
        }
        for row in rows
    ]

    count = len(commits)

    prefix_max = []
    current_max = ""

    for commit in commits:
        current_max = max(current_max, commit["end"])
        prefix_max.append(current_max)

    suffix_min = [""] * count
    current_min = None

    for index in range(count - 1, -1, -1):
        value = commits[index]["start"]
        current_min = value if current_min is None else min(current_min, value)
        suffix_min[index] = current_min

    valid = [
        index for index in range(1, count) if prefix_max[index - 1] < suffix_min[index]
    ]

    target_train = count * 0.70
    target_validation_end = count * 0.85

    candidates = []

    for train_end in valid:
        for validation_end in valid:
            if train_end >= validation_end:
                continue

            train_count = train_end
            validation_count = validation_end - train_end
            test_count = count - validation_end

            score = abs(train_end - target_train) + abs(
                validation_end - target_validation_end
            )

            candidates.append(
                {
                    "train_end": train_end,
                    "validation_end": validation_end,
                    "train_commits": train_count,
                    "validation_commits": validation_count,
                    "test_commits": test_count,
                    "score": score,
                    "train_latest": prefix_max[train_end - 1],
                    "validation_earliest": suffix_min[train_end],
                    "validation_latest": prefix_max[validation_end - 1],
                    "test_earliest": suffix_min[validation_end],
                }
            )

    candidates.sort(
        key=lambda item: (
            item["score"],
            -item["validation_commits"],
            item["train_end"],
        )
    )

    balanced = [
        item
        for item in candidates
        if item["validation_commits"] >= 10
        and item["test_commits"] >= 10
        and item["train_commits"] >= 10
    ]

    return {
        "repository": repository,
        "commit_count": count,
        "valid_boundary_count": len(valid),
        "valid_boundaries": valid,
        "candidate_count": len(candidates),
        "best_ratio_candidate": candidates[0] if candidates else None,
        "best_minimum_10_candidate": balanced[0] if balanced else None,
        "top_candidates": candidates[:10],
        "execution_performed": False,
    }


def main():
    with sqlite3.connect(DATABASE) as connection:
        repositories = [
            row[0]
            for row in connection.execute(
                "SELECT DISTINCT project FROM ci_executions ORDER BY project"
            )
        ]

        results = {
            repository: analyze_repository(connection, repository)
            for repository in repositories
        }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    for repository, report in results.items():
        print("\nREPOSITORY:", repository)
        print("COMMITS:", report["commit_count"])
        print("VALID BOUNDARIES:", report["valid_boundary_count"])
        print("CANDIDATES:", report["candidate_count"])
        print("BEST RATIO:", report["best_ratio_candidate"])
        print("BEST MINIMUM 10:", report["best_minimum_10_candidate"])


if __name__ == "__main__":
    main()
