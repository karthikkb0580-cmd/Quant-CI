from collections import Counter

from backend.app.history.schemas import HistoricalDataset


def summarize_historical_dataset(dataset: HistoricalDataset):
    builds = dataset.builds

    outcomes = Counter()

    repositories = set()
    test_ids = set()

    missing_durations = 0
    total_executions = 0

    for build in builds:
        repositories.add(build.repository)

        for test in build.tests:
            outcomes[test.outcome.value] += 1
            test_ids.add((build.repository, test.test_id))

            total_executions += 1

            if test.duration_seconds is None:
                missing_durations += 1

    return {
        "schema_version": dataset.schema_version,
        "repository_count": len(repositories),
        "build_count": len(builds),
        "test_execution_count": total_executions,
        "unique_repository_test_count": len(test_ids),
        "outcomes": dict(sorted(outcomes.items())),
        "missing_duration_count": missing_durations,
        "earliest_commit": min(
            build.committed_at for build in builds
        ).isoformat(),
        "latest_commit": max(
            build.committed_at for build in builds
        ).isoformat(),
        "execution_performed": False,
    }
