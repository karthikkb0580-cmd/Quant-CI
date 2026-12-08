export default function CollectionDiagnostics({ summary }) {
  if (!summary?.artifact_status_counts) return null;

  const metrics = [
    ["Matched artifacts", summary.matched_artifacts],
    ["Unmatched artifacts", summary.unmatched_artifacts],
    ["Expired artifacts", summary.expired_artifacts],
    ["Invalid reports", summary.invalid_reports],
    ["Unsafe archives", summary.unsafe_archives],
    ["Artifacts without JUnit", summary.artifacts_without_junit],
    ["Ambiguous attempts", summary.ambiguous_attempts],
    ["Discovered report candidates", summary.discovered_report_candidates],
    ["Artifacts with observations", summary.artifacts_with_observations],
  ];

  return (
    <section aria-label="Collection diagnostics">
      <h3>Collection diagnostics</h3>
      <div className="repository-metrics">
        {metrics.map(([name, value]) => (
          <div key={name}>
            <strong>{value ?? "Unavailable"}</strong>
            <span>{name}</span>
          </div>
        ))}
      </div>
      {summary.matched_artifacts === 0 && (
        <p>No artifacts matched the configured report patterns.</p>
      )}
      {summary.matched_artifacts > 0 &&
        summary.artifacts_with_observations === 0 && (
          <p>
            Matching artifacts were found, but no test observations were
            confirmed by this collection.
          </p>
        )}
      <details>
        <summary>Artifact status breakdown</summary>
        <ul>
          {Object.entries(summary.artifact_status_counts).map(
            ([status, count]) => (
              <li key={status}>
                {status.replaceAll("_", " ")}: {count}
              </li>
            ),
          )}
        </ul>
      </details>
    </section>
  );
}
