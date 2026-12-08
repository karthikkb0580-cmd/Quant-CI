import { requestJson } from "./api";

export function isActiveSourceJob(job) {
  return job?.status === "queued" || job?.status === "running";
}

export function sourceJobMessage(job) {
  if (!job) return "";

  if (job.cancel_requested && isActiveSourceJob(job)) {
    return "Cancellation requested. Waiting for the worker.";
  }

  switch (job.status) {
    case "queued":
      return job.attempts > 0
        ? "Analysis queued for retry."
        : "Analysis queued. Waiting for an available worker.";

    case "running":
      return `Analyzing repository. Attempt ${job.attempts}/${job.max_attempts}.`;

    case "completed":
      return "Repository source analysis completed.";

    case "cancelled":
      return "Repository source analysis cancelled.";

    case "failed":
      return `Source analysis failed: ${
        job.error_code?.replaceAll("_", " ") || "unknown error"
      }.`;

    default:
      return "Unknown analysis status.";
  }
}

export function createSourceJobClient(repositoryId, headers = {}) {
  const base = `/api/v1/repositories/${encodeURIComponent(repositoryId)}`;

  function request(path, signal, method = "GET") {
    return requestJson(`${base}${path}`, {
      method,
      signal,
      credentials: "same-origin",
      headers,
      timeout: 45000,
    });
  }

  return {
    submit: (signal) => request("/source-jobs", signal, "POST"),

    latest: async (signal) => {
      const page = await request("/source-jobs?limit=1", signal);

      if (!Array.isArray(page?.items)) {
        throw new Error("Invalid source job history response.");
      }

      return page.items[0] || null;
    },

    status: (jobId, signal) =>
      request(`/source-jobs/${encodeURIComponent(jobId)}`, signal),

    cancel: (jobId, signal) =>
      request(
        `/source-jobs/${encodeURIComponent(jobId)}/cancel`,
        signal,
        "POST",
      ),

    report: (signal) => request("/source-analysis", signal),
  };
}
