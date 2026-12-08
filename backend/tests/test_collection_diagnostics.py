from integrations.python_collector.diagnostics import collection_diagnostics


def test_empty_collection():
    result = collection_diagnostics({})
    assert result["matched_artifacts"] == 0
    assert result["processed_artifacts"] == 0


def test_processed_artifact():
    result = collection_diagnostics({
        "1": {"status": "processed", "observations": 20}
    })
    assert result["processed_artifacts"] == 1
    assert result["artifacts_with_observations"] == 1


def test_unmatched_artifact():
    result = collection_diagnostics({
        "1": {"status": "not_a_report", "observations": 0}
    })
    assert result["matched_artifacts"] == 0
    assert result["unmatched_artifacts"] == 1


def test_expired_artifact():
    result = collection_diagnostics({
        "1": {"status": "expired", "observations": 0}
    })
    assert result["expired_artifacts"] == 1


def test_invalid_report():
    result = collection_diagnostics({
        "1": {"status": "invalid_report", "observations": 0}
    })
    assert result["invalid_reports"] == 1


def test_unsafe_archive():
    result = collection_diagnostics({
        "1": {"status": "unsafe_archive", "observations": 0}
    })
    assert result["unsafe_archives"] == 1


def test_missing_junit():
    result = collection_diagnostics({
        "1": {"status": "no_junit_reports", "observations": 0}
    })
    assert result["artifacts_without_junit"] == 1


def test_dry_run_discovery():
    result = collection_diagnostics({
        "1": {"status": "discovered", "observations": 0}
    })
    assert result["discovered_report_candidates"] == 1
    assert result["processed_artifacts"] == 0


def test_mixed_collection():
    result = collection_diagnostics({
        "1": {"status": "processed", "observations": 10},
        "2": {"status": "expired", "observations": 0},
        "3": {"status": "not_a_report", "observations": 0},
        "4": {"status": "invalid_report", "observations": 0},
    })
    assert result["matched_artifacts"] == 3
    assert result["unmatched_artifacts"] == 1
    assert result["processed_artifacts"] == 1
    assert result["expired_artifacts"] == 1
    assert result["invalid_reports"] == 1
