import { useEffect, useState } from "react";
import { createSourceJobClient, isActiveSourceJob } from "../lib/sourceJobs";

export default function useSourceJob(repositoryId, token, refreshKey) {
  const [snapshot, setSnapshot] = useState(null);

  useEffect(() => {
    if (!repositoryId) return;

    const controller = new AbortController();
    const signal = controller.signal;

    const client = createSourceJobClient(
      repositoryId,
      token ? { Authorization: `Bearer ${token}` } : {},
    );

    let timer;
    let failures = 0;

    function publish(value) {
      if (!signal.aborted) {
        setSnapshot({
          repositoryId,
          token,
          refreshKey,
          ...value,
        });
      }
    }

    async function poll() {
      try {
        const job = await client.latest(signal);

        if (signal.aborted) return;

        failures = 0;

        let report = null;

        if (job?.status === "completed") {
          report = await client.report(signal);

          if (!report?.commit_sha) {
            throw new Error("Completed analysis report is unavailable.");
          }
        }

        publish({ job, report, error: "" });

        if (isActiveSourceJob(job)) {
          timer = setTimeout(poll, 3000);
        }
      } catch (failure) {
        if (signal.aborted) return;

        failures += 1;

        publish({
          job: null,
          report: null,
          error: failure.message,
        });

        if (failures < 5) {
          timer = setTimeout(poll, Math.min(30000, 3000 * 2 ** failures));
        }
      }
    }

    poll();

    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [repositoryId, token, refreshKey]);

  if (
    snapshot?.repositoryId !== repositoryId ||
    snapshot?.token !== token ||
    snapshot?.refreshKey !== refreshKey
  ) {
    return {
      job: null,
      report: null,
      error: "",
      loading: Boolean(repositoryId),
    };
  }

  return {
    job: snapshot.job,
    report: snapshot.report,
    error: snapshot.error,
    loading: false,
  };
}
