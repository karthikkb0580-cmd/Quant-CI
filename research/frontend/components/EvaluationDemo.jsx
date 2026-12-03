import { useState } from "react";
import { Link } from "react-router-dom";
import { evaluation } from "../data/evaluation";

export default function EvaluationDemo() {
  const [budget, setBudget] = useState(10);
  const result = evaluation.find((row) => row.budget === budget);
  return (
    <div className="evaluation-demo" data-reveal>
      <div className="demo-toolbar">
        <span className="mono">Quant Ci / historical evaluation</span>
        <span className="demo-badge">RECORDED RESULTS</span>
      </div>
      <div className="demo-body">
        <div className="demo-controls">
          <p id="demo-budget-label">Choose an estimated time budget</p>
          <div
            className="demo-budget-options"
            role="group"
            aria-labelledby="demo-budget-label"
          >
            {evaluation.map((row) => (
              <button
                key={row.budget}
                aria-pressed={budget === row.budget}
                onClick={() => setBudget(row.budget)}
              >
                {row.budget}%
              </button>
            ))}
          </div>
          <p>
            Of the full candidate suite’s estimated duration. Compare the
            observed failure coverage.
          </p>
          <div className="demo-reading" aria-live="polite">
            <strong>
              {result.caught}
              <span> / {result.total}</span>
            </strong>
            <span>held-out failures caught</span>
          </div>
          <Link className="text-link" to="/app/optimize?mode=historical">
            Explore the optimizer
          </Link>
        </div>
        <div className="demo-matrix">
          <div className="failure-matrix" aria-hidden="true">
            {Array.from({ length: result.total }, (_, index) => (
              <span
                key={index}
                className={index < result.caught ? "caught" : "missed"}
                style={{ transitionDelay: `${(index % 11) * 12}ms` }}
              />
            ))}
          </div>
          <div className="matrix-key">
            <span>
              <i className="key-caught" /> Caught: {result.caught}
            </span>
            <span>
              <i className="key-missed" /> Not caught:{" "}
              {result.total - result.caught}
            </span>
          </div>
          <p>
            Each tile represents one observed failure. Tile position does not
            represent execution order.
          </p>
        </div>
      </div>
      <div className="demo-footnote">
        ActiveMQ + HBase · Chronological held-out evaluation · Not a forecast
        for new repositories
      </div>
    </div>
  );
}
