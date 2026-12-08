from collections import Counter


def collection_diagnostics(completed):
    counts = Counter(
        item.get("status", "unknown")
        for item in completed.values()
    )

    return {
        "artifact_status_counts": dict(sorted(counts.items())),
        "matched_artifacts": sum(
            count
            for status, count in counts.items()
            if status != "not_a_report"
        ),
        "unmatched_artifacts": counts["not_a_report"],
        "expired_artifacts": counts["expired"],
        "invalid_reports": counts["invalid_report"],
        "unsafe_archives": counts["unsafe_archive"],
        "artifacts_without_junit": counts["no_junit_reports"],
        "ambiguous_attempts": counts["ambiguous_attempt"],
        "discovered_report_candidates": counts["discovered"],
        "processed_artifacts": counts["processed"],
        "artifacts_with_observations": sum(
            item.get("observations", 0) > 0
            for item in completed.values()
        ),
    }
