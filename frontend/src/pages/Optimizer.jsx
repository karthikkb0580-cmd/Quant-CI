import { Check, Clock3, Plus, Trash2 } from "lucide-react";
import { seconds } from "../lib/optimizer";

export default function Optimizer({ optimizer: state }) {
  const { candidates, result, busy, mode, totalDuration, budgetSeconds } =
    state;
  const historical = mode === "historical";
  const imported = mode === "csv";
  const readOnlySource = historical || imported;
  const selected = new Set(result?.selected_tests || []);
  const savings =
    result && totalDuration
      ? Math.max(
          0,
          (1 - result.estimated_duration_seconds / totalDuration) * 100,
        )
      : 0;
  return (
    <div className="workspace-content">
      <header className="page-heading">
        <p className="eyebrow">TEST SELECTION</p>
        <h1>Spend your CI budget wisely.</h1>
        <p>
          Prioritize failure risk per estimated second. Review the selection
          before running your tests.
        </p>
      </header>
      <div className="source-controls panel">
        <div className="segmented" role="group" aria-label="Test data source">
          <button
            aria-pressed={mode === "manual"}
            onClick={() => state.changeMode("manual")}
          >
            Manual tests
          </button>
          <button
            aria-pressed={historical}
            onClick={() => state.changeMode("historical")}
          >
            Historical data
          </button>
        </div>
        {historical ? (
          <div className="history-controls">
            <label htmlFor="repository">Repository</label>
            <select
              id="repository"
              value={state.repository}
              onChange={(event) => state.changeRepository(event.target.value)}
            >
              <option value="activemq">ActiveMQ</option>
              <option value="hbase">HBase</option>
            </select>
            <button
              className="button secondary"
              disabled={Boolean(busy)}
              onClick={() => state.loadHistory()}
            >
              {busy === "history" ? "Loading history…" : "Load history"}
            </button>
          </div>
        ) : imported ? (
          <p>
            CSV project: <strong>{state.csvName}</strong>. Session data; risk
            scores come from your uploaded history.
          </p>
        ) : (
          <p>
            Supply a risk score from 0 to 1 and a positive duration for each
            test.
          </p>
        )}
      </div>
      {state.error && (
        <div className="error-message" role="alert">
          {state.error}
        </div>
      )}
      <div className="optimizer-stats">
        <div>
          <span>Test candidates</span>
          <strong>{candidates.length}</strong>
        </div>
        <div>
          <span>Full suite estimate</span>
          <strong title={String(totalDuration)}>
            {seconds(totalDuration)} <small>s</small>
          </strong>
        </div>
        <div>
          <span>Execution budget</span>
          <strong title={String(budgetSeconds)}>
            {seconds(budgetSeconds)} <small>s</small>
          </strong>
        </div>
        <div>
          <span>Estimated time saved</span>
          <strong>{result ? `${savings.toFixed(1)}%` : "—"}</strong>
        </div>
      </div>
      <div className="optimizer-grid">
        <section
          className="panel budget-panel"
          aria-labelledby="budget-heading"
        >
          <p className="eyebrow">YOUR CONSTRAINT</p>
          <h2 id="budget-heading">Set an execution budget.</h2>
          <p>A percentage of this candidate list’s estimated duration.</p>
          <div className="budget-value">
            <label htmlFor="budget">Time budget</label>
            <output htmlFor="budget">{state.budgetPercent}%</output>
          </div>
          <input
            id="budget"
            className="budget-slider"
            type="range"
            min="1"
            max="100"
            value={state.budgetPercent}
            onChange={(event) => state.changeBudget(Number(event.target.value))}
          />
          <div className="range-labels" aria-hidden="true">
            <span>1%</span>
            <span>50%</span>
            <span>100%</span>
          </div>
          <p className="budget-note">
            <Clock3 size={17} aria-hidden="true" />
            <span>
              {seconds(budgetSeconds)} seconds available. Estimates use
              fractional seconds.
            </span>
          </p>
          <button
            className="button primary full-width"
            disabled={Boolean(busy) || candidates.length === 0}
            onClick={state.optimize}
          >
            {busy === "optimize" ? "Selecting tests…" : "Run optimization"}
          </button>
        </section>
        <section
          className="panel"
          aria-labelledby="summary-heading"
          aria-busy={busy === "optimize"}
        >
          <p className="eyebrow">THE RESULT</p>
          <h2 id="summary-heading">Every selection, explained.</h2>
          <div aria-live="polite">
            {result ? (
              <div className="result-summary">
                <div className="result-pair">
                  <div>
                    <span>Tests selected</span>
                    <strong>
                      {result.selected_count}
                      <small> / {result.total_candidates}</small>
                    </strong>
                  </div>
                  <div>
                    <span>Estimated duration</span>
                    <strong title={String(result.estimated_duration_seconds)}>
                      {seconds(result.estimated_duration_seconds)}
                      <small> s</small>
                    </strong>
                  </div>
                </div>
                <div className="usage-track" aria-hidden="true">
                  <div
                    style={{
                      width: `${budgetSeconds ? Math.min(100, (result.estimated_duration_seconds / budgetSeconds) * 100) : 0}%`,
                    }}
                  />
                </div>
                <p className="result-confirmation">
                  <Check size={18} aria-hidden="true" />
                  {(result.budget_utilization * 100).toFixed(1)}% of your budget
                  used
                </p>
                <p className="fine-print">
                  Greedy selection by risk per second. Duration and savings are
                  estimates, not measured CI wall-clock performance.
                </p>
              </div>
            ) : (
              <div className="empty-state">
                <span className="empty-glyph" aria-hidden="true">
                  <Clock3 size={28} />
                </span>
                <h3>
                  {busy === "optimize"
                    ? "Finding a selection…"
                    : "Ready when you are."}
                </h3>
                <p>
                  Load or add tests, choose a budget, then run optimization.
                </p>
              </div>
            )}
          </div>
        </section>
      </div>
      {result && (
        <section
          className="panel execution-order"
          aria-labelledby="order-heading"
        >
          <p className="eyebrow">SUGGESTED EXECUTION ORDER</p>
          <h2 id="order-heading">Your selected test sequence</h2>
          <p>
            Highest failure risk per estimated second first. Check test
            dependencies before using this order in CI.
          </p>
          <ol>
            {result.selected_tests.map((id) => {
              const candidate = candidates.find(
                (item) => item.test_id.trim() === id,
              );
              return (
                <li key={id}>
                  <code>{id}</code>
                  <span>
                    Risk {Number(candidate?.risk_score).toFixed(3)} ·{" "}
                    {seconds(Number(candidate?.estimated_duration))} s
                  </span>
                </li>
              );
            })}
          </ol>
          {result.selected_tests.length === 0 && (
            <p>No candidates fit this budget.</p>
          )}
        </section>
      )}
      <section
        className="panel inventory-panel"
        aria-labelledby="inventory-heading"
        aria-busy={busy === "history"}
      >
        <div className="inventory-heading">
          <div>
            <p className="eyebrow">TEST INVENTORY</p>
            <h2 id="inventory-heading">Your candidates</h2>
            <p>
              {imported
                ? "Candidates from your selected CSV project. Risk scores and test IDs are read-only."
                : historical
                  ? "Loaded from the selected repository’s training partition. Risk scores and test IDs are read-only."
                  : "Test identifiers must be unique. No tests are executed here."}
            </p>
          </div>
          {!readOnlySource && (
            <button className="button secondary" onClick={state.addCandidate}>
              <Plus size={17} aria-hidden="true" /> Add test
            </button>
          )}
        </div>
        {candidates.length ? (
          <div
            className="table-scroll"
            tabIndex={0}
            aria-label="Test candidates table"
          >
            <table>
              <thead>
                <tr>
                  <th scope="col">Test identifier</th>
                  <th scope="col">Risk score</th>
                  <th scope="col">Duration (s)</th>
                  <th scope="col">Selection</th>
                  <th scope="col">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {candidates.map((candidate, index) => (
                  <tr key={candidate.key}>
                    <td>
                      <input
                        aria-label={`Test ${index + 1} identifier`}
                        value={candidate.test_id}
                        readOnly={readOnlySource}
                        onChange={(event) =>
                          state.updateCandidate(
                            candidate.key,
                            "test_id",
                            event.target.value,
                          )
                        }
                      />
                    </td>
                    <td>
                      <input
                        aria-label={`Test ${index + 1} risk score`}
                        className="numeric-input"
                        type="number"
                        min="0"
                        max="1"
                        step="any"
                        readOnly={readOnlySource}
                        value={candidate.risk_score}
                        onChange={(event) =>
                          state.updateCandidate(
                            candidate.key,
                            "risk_score",
                            event.target.value,
                          )
                        }
                      />
                    </td>
                    <td>
                      <input
                        aria-label={`Test ${index + 1} duration in seconds`}
                        className="numeric-input"
                        type="number"
                        min="0.000001"
                        step="any"
                        value={candidate.estimated_duration}
                        onChange={(event) =>
                          state.updateCandidate(
                            candidate.key,
                            "estimated_duration",
                            event.target.value,
                          )
                        }
                      />
                    </td>
                    <td>
                      <span
                        className={`selection-state ${selected.has(candidate.test_id.trim()) ? "chosen" : ""}`}
                      >
                        {!result
                          ? "Not evaluated"
                          : selected.has(candidate.test_id.trim())
                            ? "Selected"
                            : "Skipped"}
                      </span>
                    </td>
                    <td>
                      <button
                        className="icon-button"
                        aria-label={`Remove test ${index + 1}`}
                        onClick={() => state.removeCandidate(candidate.key)}
                      >
                        <Trash2 size={17} aria-hidden="true" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-inventory" role="status">
            {busy === "history"
              ? "Loading training history…"
              : historical
                ? "Choose a repository and load its history to begin."
                : "No candidates yet. Add a test to get started."}
          </div>
        )}
      </section>
    </div>
  );
}
