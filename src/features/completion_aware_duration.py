import heapq
import math
from dataclasses import dataclass

from src.features.duration_estimator import (
    DurationEstimator,
    DurationEstimate,
)


@dataclass(frozen=True)
class CompletedExecution:
    test_id: str
    duration_seconds: float


class CompletionAwareDurationEstimator:
    def __init__(self):
        self.estimator = DurationEstimator()
        self.pending = []
        self.sequence = 0
        self.last_prediction = None

    def schedule_build(
        self,
        completion_timestamp,
        executions,
        start_timestamp=None,
    ):
        if (
            start_timestamp is not None
            and completion_timestamp < start_timestamp
        ):
            raise ValueError(
                "Build completion cannot precede its start"
            )

        if (
            self.last_prediction is not None
            and completion_timestamp <= self.last_prediction
        ):
            raise ValueError(
                "Cannot schedule an already completed build"
            )

        records = tuple(executions)

        if not records:
            raise ValueError("Build must contain executions")

        for record in records:
            if not isinstance(record, CompletedExecution):
                raise TypeError(
                    "Executions must be CompletedExecution objects"
                )

            duration = float(record.duration_seconds)

            if not math.isfinite(duration) or duration <= 0:
                raise ValueError(
                    "Execution duration must be positive and finite"
                )

        heapq.heappush(
            self.pending,
            (
                completion_timestamp,
                self.sequence,
                records,
            ),
        )

        self.sequence += 1

    def release_completed(self, prediction_timestamp):
        while (
            self.pending
            and self.pending[0][0] < prediction_timestamp
        ):
            completed_at, _, records = heapq.heappop(
                self.pending
            )

            for record in records:
                self.estimator.observe(
                    record.test_id,
                    record.duration_seconds,
                    completed_at,
                )

    def estimate(self, test_id, prediction_timestamp):
        if (
            self.last_prediction is not None
            and prediction_timestamp < self.last_prediction
        ):
            raise ValueError(
                "Prediction timestamps must be chronological"
            )

        self.release_completed(prediction_timestamp)

        result = self.estimator.estimate(
            test_id,
            prediction_timestamp,
        )

        self.last_prediction = prediction_timestamp

        return result
