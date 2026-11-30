import React, { useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Clock3,
  Cpu,
  GitBranch,
  Layers3,
  Play,
  Plus,
  ShieldCheck,
  Trash2,
  Zap
} from "lucide-react";
import "./style.css";

const initialCandidates = [];

function App() {
  const [candidates, setCandidates] = useState(initialCandidates);
  const [historicalMode, setHistoricalMode] = useState(false);
  const [repository, setRepository] = useState("activemq");
  const [budgetPercent, setBudgetPercent] = useState(50);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const totalDuration = useMemo(
    () => candidates.reduce((sum, item) => sum + Number(item.estimated_duration || 0), 0),
    [candidates]
  );

  const budgetSeconds = Math.round(totalDuration * budgetPercent / 100);

  const selected = new Set(result?.selected_tests || []);

  function updateCandidate(index, field, value) {
    setCandidates(current =>
      current.map((candidate, position) =>
        position === index
          ? { ...candidate, [field]: field === "test_id" ? value : value === "" ? "" : Number(value) }
          : candidate
      )
    );
    setResult(null);
  }

  function addCandidate() {
    setCandidates(current => [
      ...current,
      { test_id: "", risk_score: "", estimated_duration: "" }
    ]);
    setResult(null);
  }

  function removeCandidate(index) {
    setCandidates(current => current.filter((_, position) => position !== index));
    setResult(null);
  }

  async function optimize() {
    setError("");
    setResult(null);

    if (candidates.length === 0) {
      setError("Load historical tests or add a manual test before optimizing.");
      return;
    }

    const identifiers = candidates.map(item => item.test_id.trim());

    if (identifiers.some(id => !id)) {
      setError("Every test must have a valid test ID.");
      return;
    }

    if (new Set(identifiers).size !== identifiers.length) {
      setError("Duplicate test IDs are not allowed.");
      return;
    }

    if (candidates.some(item =>
      item.estimated_duration === "" ||
      !Number.isFinite(Number(item.estimated_duration)) ||
      Number(item.estimated_duration) <= 0
    )) {
      setError("Every test must have a positive estimated duration.");
      return;
    }

    if (!historicalMode && candidates.some(item =>
      item.risk_score === "" ||
      !Number.isFinite(Number(item.risk_score)) ||
      Number(item.risk_score) < 0 ||
      Number(item.risk_score) > 1
    )) {
      setError("Every manual risk score must be between 0 and 1.");
      return;
    }

    setLoading(true);

    try {
      const endpoint = historicalMode
        ? "/api/optimization/select-from-history"
        : "/api/optimization/select";

      const payload = historicalMode
        ? {
            repository,
            budget_seconds: budgetSeconds,
            candidates: candidates.map(item => ({
              test_id: item.test_id,
              estimated_duration: Number(item.estimated_duration)
            }))
          }
        : {
            budget_seconds: budgetSeconds,
            candidates
          };

      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      const responseData = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof responseData.detail === "string"
            ? responseData.detail
            : JSON.stringify(responseData.detail || "Optimization failed")
        );
      }

      setResult(responseData);
    } catch (err) {
      setError(err.message || "Unable to connect to the backend.");
    } finally {
      setLoading(false);
    }
  }

  const predictionRows = result?.predictions || [];
  const predictionMap = Object.fromEntries(
    predictionRows.map(item => [item.test_id, item])
  );


  async function loadHistoricalTests() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        `/api/optimization/historical-tests?repository=${encodeURIComponent(repository)}&limit=50`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to load historical tests");
      }

      if (!data.tests?.length) {
        throw new Error("No historical training tests found");
      }

      setCandidates(
        data.tests.map(item => ({
          test_id: item.test_id,
          risk_score: item.risk_score,
          estimated_duration: item.estimated_duration
        }))
      );
    } catch (err) {
      setError(err.message || "Unable to load historical tests");
    } finally {
      setLoading(false);
    }
  }

  const savedPercent = result && totalDuration
    ? Math.max(0, (1 - result.estimated_duration_seconds / totalDuration) * 100)
    : 0;

  return (
    <div className="app">
      <div
        style={{
          position: "fixed",
          right: 24,
          bottom: 24,
          zIndex: 1000,
          background: "#111827",
          border: "1px solid #374151",
          borderRadius: 16,
          padding: 18,
          color: "#f9fafb",
          boxShadow: "0 12px 40px rgba(0,0,0,0.35)",
          width: 280
        }}
      >
        <div style={{ fontWeight: 700, marginBottom: 12 }}>
          Risk Prediction Mode
        </div>

        <label style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <input
            type="checkbox"
            checked={historicalMode}
            onChange={event => {
              setHistoricalMode(event.target.checked);
              setResult(null);
            }}
          />
          Use historical CI data
        </label>

        {historicalMode && (
          <button
            type="button"
            onClick={loadHistoricalTests}
            disabled={loading}
            style={{
              marginTop: 12,
              width: "100%",
              padding: "10px 12px",
              borderRadius: 8,
              background: "#2563eb",
              color: "#fff",
              border: "none",
              cursor: "pointer",
              fontWeight: 600
            }}
          >
            {loading ? "Loading..." : "Load Historical Tests"}
          </button>
        )}

        {historicalMode && (
          <div style={{ marginTop: 12 }}>
            <label style={{ display: "block", marginBottom: 6 }}>
              Historical repository
            </label>

            <select
              value={repository}
              onChange={event => {
                setRepository(event.target.value);
                setCandidates([]);
                setResult(null);
              }}
              style={{
                width: "100%",
                padding: 9,
                borderRadius: 8,
                background: "#1f2937",
                color: "white",
                border: "1px solid #4b5563"
              }}
            >
              <option value="activemq">ActiveMQ</option>
              <option value="hbase">HBase</option>
            </select>

            <p style={{ fontSize: 12, opacity: 0.7 }}>
              Scores use training-partition history only.
              Test IDs must match historical records.
            </p>
          </div>
        )}

        {historicalMode && result?.predictions && (
          <div style={{ marginTop: 12, fontSize: 12 }}>
            <strong>Prediction details</strong>
            <div style={{ maxHeight: 160, overflowY: "auto", marginTop: 8 }}>
              {result.predictions.map(item => (
                <div key={item.test_id} style={{ marginBottom: 8 }}>
                  <div style={{ overflowWrap: "anywhere" }}>
                    {item.test_id}
                  </div>
                  <div>
                    Risk: {(item.risk_score * 100).toFixed(1)}%
                    {" ? "}
                    History: {item.historical_executions}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><Zap size={22} fill="currentColor" /></div>
          <div>
            <strong>QuantCI</strong>
            <span>INTELLIGENT CI</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <div className="nav-item active"><Layers3 size={18} /> Optimization</div>
        <div className="nav-item"><Activity size={18} /> Test Analytics</div>
        <div className="nav-item"><GitBranch size={18} /> CI Pipelines</div>

        <div className="sidebar-bottom">
          <div className="status-dot" />
          <div>
            <strong>Local Workspace</strong>
            <span>Backend connection checked on run</span>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> Optimization</div>
          <div className="topbadge"><ShieldCheck size={15} /> Local-first</div>
        </header>

        <div className="content">
          <div className="heading">
            <div>
              <div className="eyebrow"><span /> INTELLIGENT TEST SELECTION</div>
              <h1>Optimize your CI pipeline<span>.</span></h1>
              <p>Prioritize test execution using risk scores and estimated runtime budgets.</p>
            </div>
            <div className="version">QUANTCI / V2.0</div>
          </div>

          <div className="stats">
            <div className="stat-card">
              <div className="stat-title"><Layers3 size={17} /> Test Candidates</div>
              <div className="stat-value">{candidates.length}<span> tests</span></div>
              <div className="stat-sub">Available for optimization</div>
            </div>
            <div className="stat-card">
              <div className="stat-title"><Clock3 size={17} /> Full Suite Duration</div>
              <div className="stat-value">{totalDuration.toFixed(1)}<span> sec</span></div>
              <div className="stat-sub">Sum of supplied estimates</div>
            </div>
            <div className="stat-card">
              <div className="stat-title"><Cpu size={17} /> Execution Budget</div>
              <div className="stat-value">{budgetSeconds}<span> sec</span></div>
              <div className="stat-sub">{budgetPercent}% of estimated full suite</div>
            </div>
            <div className="stat-card highlight">
              <div className="stat-title"><Zap size={17} /> Estimated Savings</div>
              <div className="stat-value">{result ? savedPercent.toFixed(1) : "—"}<span>{result ? "%" : ""}</span></div>
              <div className="stat-sub">Calculated after optimization</div>
            </div>
          </div>

          <div className="grid">
            <section className="panel configuration">
              <div className="panel-head">
                <div>
                  <div className="section-label">01 / CONFIGURATION</div>
                  <h2>Runtime budget</h2>
                </div>
                <div className="panel-icon"><Clock3 size={19} /></div>
              </div>

              <p className="panel-description">
                Set the fraction of the estimated full-suite execution time available for selected tests.
              </p>

              <div className="budget-display">
                <span>Budget allocation</span>
                <strong>{budgetPercent}%</strong>
              </div>

              <input
                className="slider"
                type="range"
                min="5"
                max="100"
                step="5"
                value={budgetPercent}
                onChange={event => {
                  setBudgetPercent(Number(event.target.value));
                  setResult(null);
                }}
              />

              <div className="slider-labels"><span>5%</span><span>50%</span><span>100%</span></div>

              <div className="budget-note">
                <Clock3 size={17} />
                <span>{budgetSeconds} seconds available from {totalDuration.toFixed(1)} estimated seconds.</span>
              </div>

              <button
                className="optimize-button"
                onClick={optimize}
                disabled={loading || candidates.length === 0}
              >
                <Play size={17} fill="currentColor" />
                {loading ? "Optimizing..." : "Run Optimization"}
                <ArrowRight size={17} />
              </button>

              {error && <div className="error">{error}</div>}
            </section>

            <section className="panel results">
              <div className="panel-head">
                <div>
                  <div className="section-label">02 / RESULTS</div>
                  <h2>Optimization summary</h2>
                </div>
                <div className="panel-icon"><Activity size={19} /></div>
              </div>

              {!result ? (
                <div className="empty-state">
                  <div className="empty-icon"><Zap size={28} /></div>
                  <h3>Ready to optimize</h3>
                  <p>Configure your budget and run optimization to view selected tests and estimated savings.</p>
                </div>
              ) : (
                <div className="result-body">
                  <div className="result-top">
                    <div><span>Selected tests</span><strong>{result.selected_count} / {result.total_candidates}</strong></div>
                    <div><span>Estimated execution</span><strong>{result.estimated_duration_seconds.toFixed(1)}s</strong></div>
                  </div>
                  <div className="progress-track">
                    <div
                      className="progress-fill"
                      style={{ width: `${totalDuration ? result.estimated_duration_seconds / totalDuration * 100 : 0}%` }}
                    />
                  </div>
                  <div className="result-success">
                    <CheckCircle2 size={18} />
                    Estimated runtime reduction: {savedPercent.toFixed(1)}%
                  </div>
                  <p className="disclaimer">
                    Greedy risk-per-second selection. Savings are estimates, not measured CI wall-clock performance.
                  </p>
                </div>
              )}
            </section>
          </div>

          <section className="panel table-panel">
            <div className="table-heading">
              <div>
                <div className="section-label">03 / TEST INVENTORY</div>
                <h2>Test candidates</h2>
                <p>Edit the supplied test scores and duration estimates before optimization.</p>
              </div>
              <button className="add-button" onClick={addCandidate}>
                <Plus size={17} /> Add test
              </button>
            </div>

            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>TEST IDENTIFIER</th>
                    <th>RISK SCORE</th>
                    <th>EST. DURATION (SEC)</th>
                    <th>SELECTION</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {candidates.map((candidate, index) => (
                    <tr key={index}>
                      <td>
                        <input
                          className="table-input name-input"
                          value={candidate.test_id}
                          onChange={event => updateCandidate(index, "test_id", event.target.value)}
                        />
                      </td>
                      <td>
                        <input
                          className="table-input numeric-input"
                          type="number"
                          min="0"
                          max="1"
                          step="0.01"
                          value={candidate.risk_score}
                          onChange={event => updateCandidate(index, "risk_score", event.target.value)}
                        />
                      </td>
                      <td>
                        <input
                          className="table-input numeric-input"
                          type="number"
                          min="0.01"
                          step="0.1"
                          value={candidate.estimated_duration}
                          onChange={event => updateCandidate(index, "estimated_duration", event.target.value)}
                        />
                      </td>
                      <td>
                        {!result
                          ? <span className="status pending">Not evaluated</span>
                          : selected.has(candidate.test_id)
                            ? <span className="status selected"><CheckCircle2 size={13} /> Selected</span>
                            : <span className="status skipped">Skipped</span>}
                      </td>
                      <td>
                        <button className="delete-button" onClick={() => removeCandidate(index)}>
                          <Trash2 size={16} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <footer>
            <span>QUANTCI · INTELLIGENT TEST OPTIMIZATION</span>
            <span>LOCAL EXPERIMENTAL WORKSPACE</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
