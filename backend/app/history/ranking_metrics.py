import math


def validate_predictions(predictions):
    if not predictions:
        raise ValueError("Predictions cannot be empty")

    for score, label in predictions:
        if not math.isfinite(score):
            raise ValueError("Scores must be finite")

        if label not in (0, 1):
            raise ValueError("Labels must be binary")


def average_precision(predictions):
    validate_predictions(predictions)

    positives = sum(label for _, label in predictions)

    if positives == 0:
        return None

    ranked = sorted(
        predictions,
        key=lambda item: item[0],
        reverse=True,
    )

    true_positives = 0
    evaluated = 0
    previous_recall = 0.0
    result = 0.0
    index = 0

    while index < len(ranked):
        score = ranked[index][0]
        end = index

        while end < len(ranked) and ranked[end][0] == score:
            end += 1

        true_positives += sum(
            label for _, label in ranked[index:end]
        )

        evaluated += end - index

        precision = true_positives / evaluated
        recall = true_positives / positives

        result += (recall - previous_recall) * precision

        previous_recall = recall
        index = end

    return result

def roc_auc(predictions):
    validate_predictions(predictions)

    positives = sum(label for _, label in predictions)
    negatives = len(predictions) - positives

    if positives == 0 or negatives == 0:
        return None

    ranked = sorted(predictions, key=lambda item: item[0])

    rank_sum = 0.0
    index = 0

    while index < len(ranked):
        end = index + 1

        while (
            end < len(ranked)
            and ranked[end][0] == ranked[index][0]
        ):
            end += 1

        average_rank = (index + 1 + end) / 2

        positive_count = sum(
            label for _, label in ranked[index:end]
        )

        rank_sum += positive_count * average_rank
        index = end

    return (
        rank_sum - positives * (positives + 1) / 2
    ) / (positives * negatives)


def recall_at_fraction(predictions, fraction):
    validate_predictions(predictions)

    if not 0 < fraction <= 1:
        raise ValueError("Fraction must be between 0 and 1")

    positives = sum(label for _, label in predictions)

    if positives == 0:
        return None

    count = max(1, math.ceil(len(predictions) * fraction))

    ranked = sorted(
        predictions,
        key=lambda item: item[0],
        reverse=True,
    )

    selected = ranked[:count]

    detected = sum(label for _, label in selected)

    return {
        "selected": count,
        "detected_failures": detected,
        "total_failures": positives,
        "recall": detected / positives,
        "random_expected_recall": count / len(predictions),
    }


def evaluate_ranking(predictions):
    return {
        "average_precision": average_precision(predictions),
        "roc_auc": roc_auc(predictions),
        "recall_at_10_percent": recall_at_fraction(
            predictions, 0.10
        ),
        "recall_at_20_percent": recall_at_fraction(
            predictions, 0.20
        ),
        "recall_at_50_percent": recall_at_fraction(
            predictions, 0.50
        ),
    }
