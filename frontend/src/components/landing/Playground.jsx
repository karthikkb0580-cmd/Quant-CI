import { useState } from "react";
import { LockKeyhole, Check, Minus } from "lucide-react";

export default function Playground() {
  const [budget, setBudget] = useState(6);
  const selected = Math.max(2, budget);
  return (
    <div className="playground" id="playground">
      <div className="playground-config">
        <span className="illustration-label">INTERACTIVE ILLUSTRATION</span>
        <h3>
          A budget changes the selection.
          <br />
          Safety stays in place.
        </h3>
        <p>
          This educational model uses equal-duration nodes to explain the
          constraint. It does not call the production optimizer or represent
          repository results.
        </p>
        <label htmlFor="illustration-budget">
          Illustrative execution budget <strong>{budget} units</strong>
        </label>
        <input
          id="illustration-budget"
          type="range"
          min="0"
          max="12"
          step="1"
          value={budget}
          onChange={(event) => setBudget(Number(event.target.value))}
        />
        <div className="range-endpoints">
          <span>Constrained</span>
          <span>Full illustration</span>
        </div>
        <p className="playground-explanation" role="status">
          {budget < 2
            ? "The mandatory nodes exceed this illustrative budget. Both stay protected; the budget is infeasible."
            : `${selected} illustrative nodes selected, including both mandatory nodes. Estimated illustrative duration: ${selected} units.`}
        </p>
        <a className="text-link" href="/app/repositories">
          Use your own repository →
        </a>
      </div>
      <div className="playground-canvas">
        <div className="playground-node-grid">
          {Array.from({ length: 12 }, (_, index) => (
            <div
              key={index}
              className={`playground-node ${index < 2 ? "mandatory" : index < selected ? "selected" : "unselected"}`}
            >
              {index < 2 ? (
                <LockKeyhole size={18} aria-hidden="true" />
              ) : index < selected ? (
                <Check size={18} aria-hidden="true" />
              ) : (
                <Minus size={18} aria-hidden="true" />
              )}
              <span>N{String(index + 1).padStart(2, "0")}</span>
              <small>
                {index < 2
                  ? "Mandatory"
                  : index < selected
                    ? "Selected"
                    : "Unselected"}
              </small>
            </div>
          ))}
        </div>
        <div className="node-legend">
          <span>
            <i className="legend-violet" />
            Selected
          </span>
          <span>
            <i className="legend-cyan" />
            Mandatory
          </span>
          <span>
            <i />
            Unselected
          </span>
        </div>
        <p className="visual-caption">
          Interactive illustration — not live repository results.
        </p>
      </div>
    </div>
  );
}
