import SourceJobStatus from "./SourceJobStatus";
import { isActiveSourceJob } from "../lib/sourceJobs";

const metric = (value) =>
  typeof value === "number" ? value.toLocaleString() : "Not available";

export default function SourceEvidence({ model, tab }) {
  const { repository, sourceAnalysis, sourceAnalysisError } = model.detail;

  const report = sourceAnalysis;
  const activeJob = isActiveSourceJob(model.sourceJob);

  const supported =
    repository.github_metadata?.visibility === "public" &&
    repository.status === "active";

  return (
    <section className="panel">
      <p className="eyebrow">REPOSITORY INTELLIGENCE</p>
      <h2>Source analysis</h2>

      {supported && (
        <button
          type="button"
          className="button primary"
          disabled={model.busy || activeJob || model.sourceJobLoading}
          onClick={() => model.analyzeSource()}
        >
          {activeJob
            ? "Analysis in progress..."
            : model.busy
              ? "Processing..."
              : report
                ? "Refresh source analysis"
                : "Analyze repository"}
        </button>
      )}

      {!supported && (
        <p>
          Automatic source analysis currently supports verified public
          repositories.
        </p>
      )}

      {supported && <SourceJobStatus model={model} />}

      {sourceAnalysisError && <p role="alert">{sourceAnalysisError}</p>}

      {!report ? (
        <p>
          Source analysis results will appear after the repository has been
          analyzed successfully.
        </p>
      ) : (
        <>
          <p>
            Analyzed commit: <code>{report.commit_sha}</code>
          </p>

          <p>Last analyzed: {new Date(report.analyzed_at).toLocaleString()}</p>

          <div className="repository-metrics">
            {[
              ["Total files", report.summary.total_files],
              ["Source files", report.summary.source_files],
              ["Test files", report.test_file_count],
              ["Python tests", report.python_test_case_count],
              ["CI configurations", report.ci_configuration_count],
              ["High-risk findings", report.safety.high_findings],
              ["Medium-risk findings", report.safety.medium_findings],
              ["Recommended checks", report.test_plan_count],
            ].map(([label, value]) => (
              <div key={label}>
                <strong>{metric(value)}</strong>
                <span>{label}</span>
              </div>
            ))}
          </div>

          {tab === "Overview" && (
            <>
              <h3>Programming languages</h3>

              <div className="repository-metrics">
                {Object.entries(report.summary.languages || {}).map(
                  ([language, count]) => (
                    <div key={language}>
                      <strong>{metric(count)}</strong>
                      <span>{language}</span>
                    </div>
                  ),
                )}
              </div>

              <h3>Detected frameworks</h3>

              <p>
                {report.summary.frameworks?.join(", ") ||
                  "No supported frameworks detected"}
              </p>

              <h3>Static risk findings</h3>

              {report.findings.length ? (
                <ul className="repository-list">
                  {report.findings.map((item, index) => (
                    <li key={`${item.code}-${index}`}>
                      <strong>
                        {item.severity.toUpperCase()} — {item.code}
                      </strong>
                      <p>{item.message}</p>
                      <small>{item.path || "Repository"}</small>
                    </li>
                  ))}
                </ul>
              ) : (
                <p>No supported static findings detected.</p>
              )}
            </>
          )}

          {tab === "Recommendations" && (
            <>
              <h3>Recommended validation sequence</h3>

              <ol className="repository-list">
                {report.test_plan.map((item) => (
                  <li key={item.id}>
                    <strong>{item.title}</strong>
                    <p>{item.reason}</p>
                    <small>{item.instructions}</small>
                  </li>
                ))}
              </ol>

              {report.test_plan_count > report.test_plan.length && (
                <p>Showing the first 100 recommended checks.</p>
              )}
            </>
          )}

          {tab === "Readiness" && (
            <>
              <h3>Source validation requirements</h3>

              <ul>
                <li>Review reported static findings.</li>
                <li>Execute the discovered tests in CI.</li>
                <li>Import actual test durations and outcomes.</li>
                <li>Complete the required shadow evaluations.</li>
              </ul>
            </>
          )}

          <p className="repository-note">
            These are static source findings, not historical execution results.
            No repository code was executed.
          </p>
        </>
      )}
    </section>
  );
}
