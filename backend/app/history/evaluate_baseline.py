import argparse
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

from backend.app.history.failure_baseline import HistoricalFailureBaseline
from backend.app.history.ranking_metrics import average_precision, roc_auc
from backend.app.history.run_budget_metrics import evaluate_per_run_budget



def load_partition(connection, repository, commit_shas):
    if not commit_shas:
        return []

    placeholders = ",".join("?" for _ in commit_shas)

    query = f"""
        SELECT
            run_id,
            test_id,
            failed,
            observed_at
        FROM ci_executions
        WHERE project = ?
        AND commit_sha IN ({placeholders})
        ORDER BY observed_at, run_id, test_id
    """

    return connection.execute(
        query,
        [repository, *commit_shas],
    ).fetchall()


def train_baseline(model, repository, rows):
    groups = defaultdict(list)

    for run_id, test_id, failed, observed_at in rows:
        groups[(observed_at, run_id)].append((test_id, failed))

    for group in sorted(groups):
        for test_id, failed in groups[group]:
            model.update(repository, test_id, failed)


def evaluate_validation(model, repository, rows):
    predictions = []
    records = []
    failure_scores = []
    success_scores = []

    for run_id, test_id, failed, observed_at in rows:
        score = model.predict(repository, test_id)
        predictions.append((score, failed))
        records.append((run_id, score, failed))

        if failed:
            failure_scores.append(score)
        else:
            success_scores.append(score)

    total = len(predictions)
    failures = len(failure_scores)

    return {
        "executions": total,
        "failures": failures,
        "failure_rate": failures / total if total else None,
        "mean_prediction": (
            sum(score for score, _ in predictions) / total if total else None
        ),
        "mean_failed_prediction": (
            sum(failure_scores) / failures if failures else None
        ),
        "mean_success_prediction": (
            sum(success_scores) / len(success_scores)
            if success_scores else None
        ),
        "average_precision": average_precision(predictions) if total else None,
        "roc_auc": roc_auc(predictions) if total else None,
        "per_run_budget": evaluate_per_run_budget(records),
        "predictions": predictions,
    }


def evaluate_database(database, manifest):
    data = json.loads(Path(manifest).read_text(encoding="utf-8"))

    if data.get("schema_version") != "1.1":
        raise ValueError("Unsupported manifest version")

    report = {
        "schema_version": "1.0",
        "evaluation_mode": "frozen_training",
        "test_partition_evaluated": False,
        "repositories": {},
    }

    with sqlite3.connect(database) as connection:
        for repository, partitions in data["repositories"].items():
            model = HistoricalFailureBaseline()

            train_rows = load_partition(
                connection,
                repository,
                partitions["train"]["commit_shas"],
            )

            validation_rows = load_partition(
                connection,
                repository,
                partitions["validation"]["commit_shas"],
            )

            train_baseline(model, repository, train_rows)

            result = evaluate_validation(
                model,
                repository,
                validation_rows,
            )

            predictions = result.pop("predictions")

            report["repositories"][repository] = {
                "training_executions": len(train_rows),
                "validation": result,
                "prediction_count": len(predictions),
            }

    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    report = evaluate_database(args.database, args.manifest)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
