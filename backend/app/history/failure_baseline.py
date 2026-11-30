from collections import defaultdict


class HistoricalFailureBaseline:
    def __init__(self, smoothing=1.0):
        if smoothing <= 0:
            raise ValueError("Smoothing must be positive")

        self.smoothing = smoothing
        self.history = defaultdict(lambda: [0, 0])

    def predict(self, repository, test_id):
        failures, executions = self.history[(repository, test_id)]

        return (
            failures + self.smoothing
        ) / (
            executions + 2 * self.smoothing
        )

    def update(self, repository, test_id, failed):
        if failed not in (0, 1):
            raise ValueError("Outcome must be 0 or 1")

        record = self.history[(repository, test_id)]

        record[0] += failed
        record[1] += 1

    def predict_batch(self, repository, test_ids):
        return {
            test_id: self.predict(repository, test_id)
            for test_id in test_ids
        }
