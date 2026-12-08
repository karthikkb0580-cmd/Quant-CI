import { useState } from "react";

export default function RepositoryOptimize({ model }) {
  const [budget, setBudget] = useState("");
  const [commit, setCommit] = useState("");
  const [identifiers, setIdentifiers] = useState("");
  const source = model.detail?.sourceAnalysis;

  return (
    <section className="panel">
      <h2>Configure a repository recommendation</h2>
      <p>
        Supply the commit and exact test identities discovered in that checkout.
        Failure estimates come from this repository’s eligible history. Browser
        requests keep discovery unverified, so CI continues to run the full
        suite.
      </p>
      {source?.candidates?.length > 0 && (
        <>
          <button
            type="button"
            className="button secondary"
            disabled={model.busy || source?.candidates_truncated}
            onClick={() => {
              setCommit(source.commit_sha);
              setIdentifiers(source.candidates.join("\\n"));

              if (!budget) {
                setBudget("60");
              }
            }}
          >
            Use discovered tests
          </button>

          <p>
            {source.candidates.length} static test candidates available. Confirm
            their runtime identities before generating a recommendation.
            {source.candidates_truncated &&
              " This analysis contains incomplete candidate data. Refresh source analysis before using the discovered tests."}
          </p>
        </>
      )}

      <form
        onSubmit={(event) => {
          event.preventDefault();
          model.optimize({
            commit_sha: commit.trim(),
            budget_seconds: Number(budget),
            discovery_complete: false,
            candidates: identifiers
              .split("\n")
              .map((id) => id.trim())
              .filter(Boolean)
              .map((canonical_id) => ({ canonical_id })),
          });
        }}
      >
        <label>
          Commit SHA
          <input
            required
            pattern="[0-9a-fA-F]{7,64}"
            value={commit}
            onChange={(event) => setCommit(event.target.value)}
          />
        </label>
        <label>
          Estimated execution budget in seconds
          <input
            type="number"
            required
            min="0"
            max="31536000"
            step="any"
            value={budget}
            onChange={(event) => setBudget(event.target.value)}
          />
        </label>
        <label>
          Candidate test identities, one per line
          <textarea
            required
            rows={6}
            value={identifiers}
            onChange={(event) => setIdentifiers(event.target.value)}
          />
        </label>
        <button className="button primary" disabled={model.busy}>
          Generate recommendation
        </button>
      </form>
    </section>
  );
}
