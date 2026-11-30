import argparse
import json
import math
import sqlite3
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from backend.app.history.failure_baseline import HistoricalFailureBaseline
from backend.app.history.ranking_metrics import average_precision, roc_auc
from backend.app.history.run_budget_metrics import evaluate_per_run_budget


class HistoricalMLModel:
    def __init__(self):
        self.history = defaultdict(lambda: [0, 0, 0.0])
        self.model = None
        self.prior = 0.0

    def features(self, repository, test_id):
        failures, executions, duration_sum = self.history[
            (repository, test_id)
        ]

        return [
            math.log1p(failures),
            math.log1p(executions),
            (failures + 1) / (executions + 2),
            math.log1p(duration_sum / executions) if executions else 0.0,
        ]

    def update(self, repository, test_id, failed, duration):
        record = self.history[(repository, test_id)]
        record[0] += int(failed)
        record[1] += 1
        record[2] += max(0.0, float(duration or 0.0))

    def fit(self, examples, labels):
        if len(set(labels)) < 2:
            raise ValueError("Training requires both classes")

        self.prior = sum(labels) / len(labels)

        self.model = LogisticRegression(
            max_iter=500,
            class_weight="balanced",
            random_state=42,
        )

        self.model.fit(np.asarray(examples), np.asarray(labels))

    def predict(self, repository, test_id):
        if self.model is None:
            raise RuntimeError("Model not trained")

        features = np.asarray(
            [self.features(repository, test_id)]
        )

        return float(self.model.predict_proba(features)[0, 1])


def load_partition(connection, repository, commit_shas):
    if not commit_shas:
        return []

    placeholders = ",".join("?" for _ in commit_shas)

    return connection.execute(
        f"""
        SELECT run_id, test_id, failed, observed_at, duration_seconds
        FROM ci_executions
        WHERE project = ?
        AND commit_sha IN ({placeholders})
        ORDER BY observed_at, run_id, test_id
        """,
        [repository, *commit_shas],
    ).fetchall()


def train_model(repository, rows):
    model = HistoricalMLModel()
    baseline = HistoricalFailureBaseline()

    examples = []
    labels = []

    for run_id, test_id, failed, observed_at, duration in rows:
        examples.append(model.features(repository, test_id))
        labels.append(failed)

        model.update(repository, test_id, failed, duration)
        baseline.update(repository, test_id, failed)

    model.fit(examples, labels)

    return model, baseline


def evaluate_model(model, repository, rows):
    predictions = []
    records = []

    for run_id, test_id, failed, observed_at, duration in rows:
        score = model.predict(repository, test_id)

        predictions.append((score, failed))
        records.append((run_id, score, failed))

    return {
        "average_precision": average_precision(predictions),
        "roc_auc": roc_auc(predictions),
        "per_run_budget": evaluate_per_run_budget(records),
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
        raise ValueError("Unsupported split manifest")

    report = {
        "schema_version": "1.0",
        "evaluation_mode": "chronological_train_validation",
        "test_partition_evaluated": False,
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

            model, baseline = train_model(repository, training)

            report["repositories"][repository] = {
                "training_executions": len(training),
                "validation_executions": len(validation),
                "validation_failures": sum(row[2] for row in validation),
                "ml": evaluate_model(model, repository, validation),
                "baseline": evaluate_model(
                    baseline, repository, validation
                ),
            }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
