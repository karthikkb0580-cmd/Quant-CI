import { isActiveSourceJob, sourceJobMessage } from "../lib/sourceJobs";

export default function SourceJobStatus({ model }) {
  const job = model.sourceJob;
  const active = isActiveSourceJob(job);

  return (
    <div className="repository-note">
      {model.sourceJobLoading && (
        <p role="status">Checking analysis status...</p>
      )}

      {job && (
        <>
          <p role="status" aria-live="polite">
            {sourceJobMessage(job)}
          </p>

          <div className="repository-metrics">
            <div>
              <strong>{job.status}</strong>
              <span>Analysis status</span>
            </div>

            <div>
              <strong>
                {job.attempts}/{job.max_attempts}
              </strong>
              <span>Attempts</span>
            </div>
          </div>

          {active && (
            <button
              type="button"
              className="button secondary"
              disabled={model.busy || job.cancel_requested}
              onClick={model.cancelSourceAnalysis}
            >
              {job.cancel_requested
                ? "Cancellation requested"
                : "Cancel analysis"}
            </button>
          )}
        </>
      )}

      {model.sourceJobError && <p role="alert">{model.sourceJobError}</p>}

      <button
        type="button"
        className="button secondary"
        disabled={model.sourceJobLoading}
        onClick={model.refreshSourceJob}
      >
        Refresh status
      </button>
    </div>
  );
}
