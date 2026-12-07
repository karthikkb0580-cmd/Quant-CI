import { useEffect, useRef, useState } from "react";
import { requestJson } from "../lib/api";

export default function RepositoryAnalysis({ repository }) {
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [progress, setProgress] = useState("");
  const pending = useRef(null);

  useEffect(() => {
    return () => pending.current?.abort();
  }, []);

  async function analyze() {
    pending.current?.abort();

    const controller = new AbortController();
    pending.current = controller;

    setBusy(true);
    setError("");
    setReport(null);
    setProgress("Retrieving repository source");

    try {
      const upload = await requestJson("/api/v1/intelligence/github", {
        method: "POST",
        signal: controller.signal,
        timeout: 195000,
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          url: repository.url,
        }),
      });

      if (controller.signal.aborted) return;

      setProgress("Analyzing source files and discovering tests");

      const result = await requestJson(
        `/api/v1/intelligence/uploads/${upload.upload_id}/review`,
        {
          method: "POST",
          signal: controller.signal,
          timeout: 90000,
          headers: {
            "Content-Type": "application/json",
            "X-Upload-Token": upload.access_token,
          },
          body: JSON.stringify({
            budget_seconds: 60,
            estimates: {},
          }),
        },
      );

      if (!controller.signal.aborted) {
        setReport(result);
        setProgress("Source analysis completed");
      }
    } catch (failure) {
      if (!controller.signal.aborted) {
        setError(failure.message);
        setProgress("");
      }
    } finally {
      if (!controller.signal.aborted) {
        setBusy(false);
      }
    }
  }

  const publicRepository = repository.github_metadata?.visibility === "public";

  const summary = report?.summary;
  const discovery = report?.test_discovery;
  const safety = report?.safety;

  const metrics = report
    ? [
        ["Files inventoried", summary?.total_files],
        ["Source files", summary?.source_files],
        ["Test files", discovery?.test_file_count],
        ["Discovered Python tests", discovery?.python_test_case_count],
        ["CI configurations", discovery?.ci_configuration_count],
        ["High-risk findings", safety?.high_findings],
        ["Medium-risk findings", safety?.medium_findings],
        ["Low-risk findings", safety?.low_findings],
        ["ML model indicators", report.models?.length],
        ["Recommended checks", report.test_plan?.length],
      ]
    : [];

  return (
    <section className="panel">
      <p className="eyebrow">REPOSITORY SOURCE INTELLIGENCE</p>

      <h2>Repository Analysis</h2>

      <p>
        Inspect actual source files, discover supported tests and identify
        static risk indicators independently of historical CI data.
      </p>

      {publicRepository ? (
        <button
          type="button"
          className="button primary"
          disabled={busy}
          onClick={analyze}
        >
          {busy
            ? "Analyzing repository..."
            : report
              ? "Refresh source analysis"
              : "Analyze repository"}
        </button>
      ) : (
        <p>
          Source analysis currently supports verified public repositories.
          Private source retrieval requires additional authorization support.
        </p>
      )}

      {progress && <p role="status">{progress}</p>}

      {error && (
        <div className="repository-error" role="alert">
          {error}
        </div>
      )}

      {report && (
        <>
          <div className="repository-metrics">
            {metrics.map(([label, value]) => (
              <div key={label}>
                <strong>
                  {typeof value === "number"
                    ? value.toLocaleString()
                    : "Unavailable"}
                </strong>
                <span>{label}</span>
              </div>
            ))}
          </div>

          <h3>Programming languages</h3>

          {Object.keys(summary?.languages || {}).length ? (
            <div className="repository-metrics">
              {Object.entries(summary.languages).map(([language, count]) => (
                <div key={language}>
                  <strong>{count}</strong>
                  <span>{language} files</span>
                </div>
              ))}
            </div>
          ) : (
            <p>No supported source languages detected.</p>
          )}

          <h3>Detected frameworks</h3>

          <p>
            {summary?.frameworks?.length
              ? summary.frameworks.join(", ")
              : "No supported frameworks detected"}
          </p>

          <h3>Discovered test cases</h3>

          {discovery?.python_test_cases?.length ? (
            <ul className="repository-list">
              {discovery.python_test_cases.slice(0, 50).map((item) => (
                <li key={item.id}>
                  <strong>{item.id}</strong>
                  <small>{item.file}</small>
                </li>
              ))}
            </ul>
          ) : (
            <p>No supported individual Python test cases discovered.</p>
          )}

          <h3>Static findings</h3>

          {report.findings?.length ? (
            <ul className="repository-list">
              {report.findings.slice(0, 30).map((item, index) => (
                <li key={`${item.code}-${index}`}>
                  <strong>
                    {item.severity.toUpperCase()} - {item.code}
                  </strong>
                  <p>{item.message}</p>
                  <small>
                    {item.path || "Repository"}
                    {item.line ? `:${item.line}` : ""}
                  </small>
                </li>
              ))}
            </ul>
          ) : (
            <p>No supported static findings detected.</p>
          )}

          <p className="repository-note">
            This report describes the public default-branch source snapshot. No
            repository code was executed. Static findings are not measured
            failure probabilities or security certification.
          </p>
        </>
      )}
    </section>
  );
}
