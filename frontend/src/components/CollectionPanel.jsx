import { useState } from "react";
import CollectionDiagnostics from "./CollectionDiagnostics";

const label = (value) => value.replaceAll("_", " ");
const metric = (value) => (value == null ? "Unavailable" : value);

export default function CollectionPanel({ model }) {
  const [token, setToken] = useState("");
  const [days, setDays] = useState(30);
  const [dryRun, setDryRun] = useState(false);
  const [allArtifacts, setAllArtifacts] = useState(false);
  const jobs = model.detail.collections.items;
  const latest = jobs[0];
  const active = latest && ["queued", "collecting"].includes(latest.status);
  const stale = active && latest.interrupted;
  return (
    <section className="panel">
      <p className="eyebrow">GITHUB ACTIONS HISTORY</p>
      <h2>
        {stale
          ? "Collection interrupted"
          : latest
            ? label(latest.status)
            : "Waiting for historical collection"}
      </h2>
      <p>
        Collect downloadable JUnit reports. Missing or expired artifacts stay
        unavailable. Historical reports have unverified completeness and cannot
        establish selective-execution readiness.
      </p>
      <form
        onSubmit={async (event) => {
          event.preventDefault();
          const credential = token.trim();
          setToken("");
          await model.collect({
            history_days: Number(days),
            dry_run: dryRun,
            ...(allArtifacts && dryRun ? { artifact_patterns: ["*"] } : {}),
            ...(credential ? { github_token: credential } : {}),
          });
        }}
      >
        <label>
          History window in days
          <input
            type="number"
            min="1"
            max="365"
            required
            value={days}
            onChange={(event) => setDays(event.target.value)}
          />
        </label>
        <label>
          GitHub read-only token (optional for public discovery)
          <input
            type="password"
            autoComplete="off"
            value={token}
            onChange={(event) => setToken(event.target.value)}
          />
        </label>
        <p>
          Use a fine-grained token limited to this repository with Actions read
          access. It is used only for this collection and is not saved.
        </p>
        <label>
          Collection mode
          <select
            value={String(dryRun)}
            onChange={(event) => setDryRun(event.target.value === "true")}
          >
            <option value="false">Download and validate reports</option>
            <option value="true">Discover available artifacts only</option>
          </select>
        </label>
        {dryRun && (
          <label>
            <input
              type="checkbox"
              checked={allArtifacts}
              onChange={(event) => setAllArtifacts(event.target.checked)}
            />
            Discover artifacts regardless of their names
          </label>
        )}
        <button
          className="button primary"
          disabled={model.busy || (active && !stale)}
        >
          Collect history
        </button>
      </form>
      {latest && (
        <>
          <div className="repository-metrics">
            <div>
              <strong>{metric(latest.summary.discovered_runs)}</strong>
              <span>Discovered workflow runs</span>
            </div>
            <div>
              <strong>{metric(latest.summary.examined_artifacts)}</strong>
              <span>Examined artifacts</span>
            </div>
            <div>
              <strong>{metric(latest.summary.processed_artifacts)}</strong>
              <span>Processed artifacts</span>
            </div>
            <div>
              <strong>{metric(latest.summary.report_observations)}</strong>
              <span>Observations in processed reports</span>
            </div>
          </div>
          <CollectionDiagnostics summary={latest.summary} />
          {latest.error_code && (
            <p role="alert">
              Collection needs attention: {label(latest.error_code)}. Check
              repository access and retry.
            </p>
          )}
          {latest.summary.run_limit_reached && (
            <p>
              The configured run limit was reached; this collection does not
              cover all available history.
            </p>
          )}
          {latest.summary.artifact_limit_reached && (
            <p>
              The artifact limit was reached. Use a narrower collection window
              or increase the API collection limit.
            </p>
          )}
          <div className="repository-toolbar">
            {active && !stale ? (
              <button
                className="button secondary"
                disabled={model.busy || latest.cancel_requested}
                onClick={() => model.cancelCollection(latest.id)}
              >
                {latest.cancel_requested
                  ? "Cancellation requested"
                  : "Cancel collection"}
              </button>
            ) : (
              <button
                className="button secondary"
                disabled={model.busy}
                onClick={() => {
                  const credential = token.trim();
                  setToken("");
                  model.resumeCollection(latest.id, credential);
                }}
              >
                Resume checkpoint
              </button>
            )}
          </div>
          <p>
            Last update: {new Date(latest.updated_at).toLocaleString()}.
            Reprocessing reports does not duplicate stored execution
            observations.
          </p>
        </>
      )}
      {!active && (
        <p>
          If no reports are available, open Integration to collect future
          full-suite results from your CI workflow.
        </p>
      )}
      {jobs.length > 1 && (
        <details>
          <summary>Previous collections</summary>
          <ul>
            {jobs.slice(1).map((job) => (
              <li key={job.id}>
                {new Date(job.created_at).toLocaleString()} ·{" "}
                {label(job.status)}
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
