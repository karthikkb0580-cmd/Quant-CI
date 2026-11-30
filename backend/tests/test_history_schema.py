from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from backend.app.history.schemas import HistoricalBuild, HistoricalDataset
from backend.app.history.validation import summarize_historical_dataset


def valid_build():
    return {
        "repository": "example/project",
        "build_id": "build-001",
        "commit_sha": "a1b2c3d",
        "committed_at": "2026-11-29T10:30:00Z",
        "changed_files": ["src/core.py"],
        "tests": [
            {
                "test_id": "tests/test_core.py::test_example",
                "outcome": "failed",
                "duration_seconds": 1.25,
            }
        ],
    }


def test_valid_historical_build():
    build = HistoricalBuild.model_validate(valid_build())

    assert build.repository == "example/project"
    assert build.commit_sha == "a1b2c3d"
    assert build.committed_at.tzinfo is not None


def test_rejects_invalid_sha():
    data = valid_build()
    data["commit_sha"] = "invalid"

    with pytest.raises(ValidationError):
        HistoricalBuild.model_validate(data)


def test_rejects_naive_timestamp():
    data = valid_build()
    data["committed_at"] = datetime(2026, 11, 29, 10, 30)

    with pytest.raises(ValidationError):
        HistoricalBuild.model_validate(data)


def test_rejects_path_traversal():
    data = valid_build()
    data["changed_files"] = ["../../secret.txt"]

    with pytest.raises(ValidationError):
        HistoricalBuild.model_validate(data)


def test_rejects_duplicate_test_ids():
    data = valid_build()
    data["tests"].append(data["tests"][0].copy())

    with pytest.raises(ValidationError):
        HistoricalBuild.model_validate(data)


def test_rejects_negative_duration():
    data = valid_build()
    data["tests"][0]["duration_seconds"] = -1

    with pytest.raises(ValidationError):
        HistoricalBuild.model_validate(data)


def test_rejects_unknown_outcome():
    data = valid_build()
    data["tests"][0]["outcome"] = "unknown"

    with pytest.raises(ValidationError):
        HistoricalBuild.model_validate(data)


def test_rejects_duplicate_builds():
    build = valid_build()

    with pytest.raises(ValidationError):
        HistoricalDataset.model_validate({
            "builds": [build, build.copy()]
        })


def test_dataset_summary():
    dataset = HistoricalDataset.model_validate({
        "builds": [valid_build()]
    })

    result = summarize_historical_dataset(dataset)

    assert result["build_count"] == 1
    assert result["test_execution_count"] == 1
    assert result["outcomes"]["failed"] == 1
    assert result["execution_performed"] is False


def test_missing_duration_is_preserved():
    data = valid_build()
    data["tests"][0]["duration_seconds"] = None

    dataset = HistoricalDataset.model_validate({
        "builds": [data]
    })

    result = summarize_historical_dataset(dataset)

    assert result["missing_duration_count"] == 1
