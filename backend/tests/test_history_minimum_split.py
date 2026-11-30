from backend.app.history.chronological_split import find_valid_boundaries


def test_minimum_partition_commits():
    commits = [
        {
            "earliest_observed_at": f"2023-01-{index + 1:02d}",
            "latest_observed_at": f"2023-01-{index + 1:02d}",
        }
        for index in range(30)
    ]

    train_end, validation_end = find_valid_boundaries(
        commits,
        0.70,
        0.15,
        min_partition_commits=10,
    )

    assert train_end >= 10
    assert validation_end - train_end >= 10
    assert 30 - validation_end >= 10


def test_default_boundary_behavior():
    commits = [
        {
            "earliest_observed_at": f"2023-01-{index + 1:02d}",
            "latest_observed_at": f"2023-01-{index + 1:02d}",
        }
        for index in range(20)
    ]

    train_end, validation_end = find_valid_boundaries(
        commits,
        0.70,
        0.15,
    )

    assert train_end == 14
    assert validation_end == 17
