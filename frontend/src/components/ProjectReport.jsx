import { useState } from "react";
import {
  Download,
  ShieldAlert,
  ListOrdered,
  ScanSearch,
  ArrowUpRight,
} from "lucide-react";
import "./project-report.css";

const words = (value) => value.replaceAll("_", " ");
const statusLabels = {
  needs_review: "Review required",
  validation_required: "Validation required",
  insufficient_evidence: "Insufficient evidence",
};

function Location({ path, line }) {
  return path ? (
    <code className="evidence-location">
      {path}
      {line ? `:${line}` : ""}
    </code>
  ) : null;
}

function downloadReport(report) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = "quantci-project-review.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function ProjectReport({ report, sourceName, onBudget, busy }) {
  const [budget, setBudget] = useState(String(report.budget.requested_seconds));
  const [estimates, setEstimates] = useState(() =>
    Object.fromEntries(
      report.test_plan
        .filter((item) => item.estimated_seconds !== null)
        .map((item) => [item.id, String(item.estimated_seconds)]),
    ),
  );
  const [tab, setTab] = useState("findings");
  const [visibleSteps, setVisibleSteps] = useState(30);
  const applied = Object.fromEntries(
    report.test_plan
      .filter((item) => item.estimated_seconds !== null)
      .map((item) => [item.id, item.estimated_seconds]),
  );
  const values = Object.fromEntries(
    Object.entries(estimates)
      .filter(([, value]) => value !== "")
      .map(([id, value]) => [id, Number(value)]),
  );
  const dirty =
    Number(budget) !== report.budget.requested_seconds ||
    JSON.stringify(values) !== JSON.stringify(applied);
  const valid =
    budget.trim() !== "" &&
    Number.isFinite(Number(budget)) &&
    Number(budget) >= 0 &&
    Number(budget) <= 604800 &&
    Object.values(values).every(
      (value) => Number.isFinite(value) && value > 0 && value <= 604800,
    );
  const tabs = [
    ["findings", "Risks & errors", ShieldAlert],
    ["models", "Models & applications", ScanSearch],
    ["plan", "Test sequence", ListOrdered],
  ];

  return (
    <section className="project-report" aria-labelledby="report-heading">
      <div className="report-heading">
        <div>
          <p className="eyebrow">YOUR SOURCE REVIEW / 02</p>
          <h2 id="report-heading">Evidence first. Next steps clear.</h2>
          <p className="report-source">
            Analyzed source: <strong>{sourceName || "Uploaded project"}</strong>
          </p>
        </div>
        <button
          className="button secondary"
          onClick={() => downloadReport(report)}
        >
          <Download size={17} aria-hidden="true" /> Export report
        </button>
      </div>
      <div className="report-overview">
        <div className="safety-verdict">
          <ShieldAlert size={24} aria-hidden="true" />
          <span>Safety assessment</span>
          <strong>{statusLabels[report.safety.status]}</strong>
          <p>{report.safety.risk_basis}. Tests have not been run.</p>
        </div>
        <dl className="report-metrics">
          <div>
            <dt>High-priority findings</dt>
            <dd>{report.safety.high_findings}</dd>
          </div>
          <div>
            <dt>Model indicators</dt>
            <dd>{report.models.length}</dd>
          </div>
          <div>
            <dt>Ordered checks</dt>
            <dd>{report.test_plan.length}</dd>
          </div>
          <div>
            <dt>Files inventoried</dt>
            <dd>{report.summary.total_files}</dd>
          </div>
        </dl>
      </div>
      <form
        className="review-budget"
        onSubmit={(event) => {
          event.preventDefault();
          if (valid) onBudget(Number(budget), values);
        }}
      >
        <div>
          <p className="eyebrow">TIME BUDGET</p>
          <label htmlFor="review-budget">Available seconds</label>
          <div className="budget-input-row">
            <input
              id="review-budget"
              type="number"
              min="0"
              max="604800"
              step="any"
              required
              value={budget}
              disabled={busy}
              onChange={(event) => setBudget(event.target.value)}
            />
            <button className="button primary" disabled={busy || !valid}>
              Apply budget
            </button>
          </div>
        </div>
        <div className="budget-explanation">
          <strong>
            {report.budget.scheduled_checks} checks scheduled ·{" "}
            {report.budget.scheduled_seconds.toLocaleString()} /{" "}
            {report.budget.requested_seconds.toLocaleString()} s
          </strong>
          <p>
            {report.budget.unmeasured_checks} checks need duration estimates.
            Add them in Test sequence. The plan stops at the first unknown or
            over-budget check.
          </p>
          <p className="fine-print">
            Durations are your estimates. Measured time savings and monetary
            cost are unknown from source alone.
          </p>
          {dirty && (
            <p className="budget-dirty" role="status">
              Changes not applied. The totals above describe the last applied
              budget.
            </p>
          )}
        </div>
      </form>
      <div
        className="report-tabs"
        role="tablist"
        aria-label="Project report sections"
      >
        {tabs.map(([id, label, Icon]) => (
          <button
            key={id}
            id={`tab-${id}`}
            role="tab"
            aria-selected={tab === id}
            aria-controls={`report-${id}`}
            tabIndex={tab === id ? 0 : -1}
            onClick={() => setTab(id)}
            onKeyDown={(event) => {
              const index = tabs.findIndex(([item]) => item === id);
              const next =
                event.key === "ArrowRight"
                  ? (index + 1) % tabs.length
                  : event.key === "ArrowLeft"
                    ? (index + tabs.length - 1) % tabs.length
                    : event.key === "Home"
                      ? 0
                      : event.key === "End"
                        ? tabs.length - 1
                        : null;
              if (next !== null) {
                event.preventDefault();
                setTab(tabs[next][0]);
                document.getElementById(`tab-${tabs[next][0]}`).focus();
              }
            }}
          >
            <Icon size={18} aria-hidden="true" />
            {label}
          </button>
        ))}
      </div>
      <div
        id={`report-${tab}`}
        role="tabpanel"
        aria-labelledby={`tab-${tab}`}
        tabIndex={0}
        className="report-body"
      >
        {tab === "findings" && (
          <>
            <h3>What needs your attention</h3>
            <p>
              Confirmed parser errors and review indicators are labeled
              separately. An absent finding does not establish safety.
            </p>
            <div className="findings-list">
              {report.findings.length ? (
                report.findings.map((item, index) => (
                  <article
                    className="finding-row"
                    key={`${item.code}-${index}`}
                  >
                    <span className={`severity severity-${item.severity}`}>
                      {item.severity}
                    </span>
                    <div>
                      <span className="finding-certainty">
                        {item.certainty === "confirmed"
                          ? "Confirmed source error"
                          : "Review indicator"}
                      </span>
                      <p>{item.message}</p>
                      <Location {...item} />
                    </div>
                  </article>
                ))
              ) : (
                <p>
                  No supported static findings detected. Runtime, dependency,
                  and dataset validation are still required.
                </p>
              )}
            </div>
          </>
        )}
        {tab === "models" && (
          <>
            <h3>Where these model families can help</h3>
            <p>
              Applications below are possibilities for the detected model
              family. They do not verify that this project is trained or
              suitable for deployment.
            </p>
            {report.models.length ? (
              <div className="model-list">
                {report.models.map((model, index) => (
                  <article
                    className="model-item"
                    key={`${model.path}-${model.line}-${index}`}
                  >
                    <div className="model-title">
                      <h4>{model.name}</h4>
                      <ArrowUpRight size={20} aria-hidden="true" />
                    </div>
                    <span className="quiet-badge">
                      {model.framework} / {model.task}
                    </span>
                    <ul>
                      {model.applications.map((application) => (
                        <li key={application}>{application}</li>
                      ))}
                    </ul>
                    <p>{model.validation_needed}</p>
                    <details>
                      <summary>Recommended model tests</summary>
                      <p>
                        <strong>Start with:</strong>{" "}
                        {model.recommended_validation.first_test}
                      </p>
                      <ul>
                        {model.recommended_validation.metrics.map((metric) => (
                          <li key={metric}>{metric}</li>
                        ))}
                      </ul>
                      <p>{model.recommended_validation.selection_rule}</p>
                    </details>
                    <small>{model.evidence}</small>
                    <Location {...model} />
                  </article>
                ))}
              </div>
            ) : (
              <p>
                No supported model constructor was recognized. This can happen
                with custom models, unsupported languages, configuration-driven
                models, or missing source files.
              </p>
            )}
          </>
        )}
        {tab === "plan" && (
          <>
            <h3>Run the inexpensive checks first.</h3>
            <p>
              Follow the numbered stages and stop to fix failures before
              advancing. Names classify existing tests; this is a suggested
              order, not a proven dependency graph. No checks have been
              executed.
            </p>
            <ol className="test-plan">
              {report.test_plan.slice(0, visibleSteps).map((item) => (
                <li key={item.id}>
                  <span className="plan-number">
                    {String(item.order).padStart(2, "0")}
                  </span>
                  <div className="plan-content">
                    <div className="plan-title">
                      <div>
                        <span className="eyebrow">{item.stage_title}</span>
                        <h4>{item.title}</h4>
                      </div>
                      <span className="quiet-badge">
                        {item.kind === "recommended_check"
                          ? "To implement / review"
                          : "Discovered · not run"}
                      </span>
                    </div>
                    <p>{item.reason}</p>
                    <details>
                      <summary>Instructions & acceptance criteria</summary>
                      <p>
                        <strong>Do:</strong> {item.instructions}
                      </p>
                      <p>
                        <strong>Pass condition:</strong> {item.expected_result}
                      </p>
                      <p>
                        <strong>Previous stage:</strong>{" "}
                        {item.prerequisite
                          ? words(item.prerequisite)
                          : "Start here"}
                      </p>
                      {item.invocation && (
                        <>
                          <p>
                            Suggested argument list, for a trusted isolated
                            environment:
                          </p>
                          <code className="command-args">
                            {JSON.stringify(item.invocation)}
                          </code>
                        </>
                      )}
                      <Location {...item} />
                    </details>
                    <div className="estimate-row">
                      <label htmlFor={`duration-${item.order}`}>
                        Estimated seconds
                        <input
                          id={`duration-${item.order}`}
                          type="number"
                          min="0.000001"
                          max="604800"
                          step="any"
                          placeholder="Unknown"
                          value={estimates[item.id] ?? ""}
                          disabled={busy}
                          onChange={(event) =>
                            setEstimates({
                              ...estimates,
                              [item.id]: event.target.value,
                            })
                          }
                        />
                      </label>
                      <span
                        className={`plan-status ${item.budget_status === "scheduled" ? "is-scheduled" : ""}`}
                      >
                        {words(item.budget_status)}
                      </span>
                    </div>
                  </div>
                </li>
              ))}
            </ol>
            {visibleSteps < report.test_plan.length && (
              <button
                className="button secondary"
                onClick={() => setVisibleSteps(visibleSteps + 30)}
              >
                Show next 30 checks ({report.test_plan.length - visibleSteps}{" "}
                remaining)
              </button>
            )}
          </>
        )}
      </div>
      <details className="report-scope">
        <summary>Analysis coverage & missing evidence</summary>
        <p>{report.coverage.scope}</p>
        <p>
          {report.coverage.parsed_python_units} source units parsed;{" "}
          {report.coverage.skipped.length} skipped. Languages:{" "}
          {Object.keys(report.summary.languages).join(", ") || "None detected"}.
        </p>
        <ul>
          {report.coverage.skipped.map((item, index) => (
            <li key={index}>
              {item.path}: {item.reason}
            </li>
          ))}
        </ul>
        <h4>Still needed to assess deployment</h4>
        <ul>
          {report.missing_evidence.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
        <h4>Limits of this review</h4>
        <ul>
          {report.limitations.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
        <p>
          Export the report for complete file metrics, discovered tests, model
          artifact inventory, and source signals.
        </p>
      </details>
    </section>
  );
}
