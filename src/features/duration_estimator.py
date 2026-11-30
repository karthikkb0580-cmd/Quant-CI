from dataclasses import dataclass
from statistics import median
import math


@dataclass(frozen=True)
class DurationEstimate:
    seconds: float | None
    source: str
    observations: int

    @property
    def available(self):
        return self.seconds is not None


class DurationEstimator:
    def __init__(self):
        self._durations = {}
        self._global_durations = []
        self._last_completion = None

    def observe(self, test_id, duration_seconds, completed_at):
        duration = float(duration_seconds)

        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("Duration must be finite and positive")

        if self._last_completion is not None:
            if completed_at < self._last_completion:
                raise ValueError(
                    "Observations must be processed in completion order"
                )

        self._durations.setdefault(test_id, []).append(duration)
        self._global_durations.append(duration)
        self._last_completion = completed_at

    def estimate(self, test_id, prediction_at):
        if self._last_completion is not None:
            if prediction_at <= self._last_completion:
                raise ValueError(
                    "Prediction must occur after observed completions"
                )

        durations = self._durations.get(test_id, [])

        if durations:
            return DurationEstimate(
                seconds=float(median(durations)),
                source="test_history_median",
                observations=len(durations),
            )

        if self._global_durations:
            return DurationEstimate(
                seconds=float(median(self._global_durations)),
                source="completed_history_median",
                observations=len(self._global_durations),
            )

        return DurationEstimate(
            seconds=None,
            source="unavailable",
            observations=0,
        )
