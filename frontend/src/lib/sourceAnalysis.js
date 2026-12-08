function waitForRetry(milliseconds, signal) {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(signal.reason);
      return;
    }

    const abort = () => {
      clearTimeout(timer);
      signal?.removeEventListener("abort", abort);
      reject(signal.reason);
    };

    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", abort);
      resolve();
    }, milliseconds);

    signal?.addEventListener("abort", abort, { once: true });
  });
}

export async function requestSourceAnalysis(
  url,
  options = {},
  onRetry = () => {},
) {
  const { signal, ...requestOptions } = options;
  const maxRetries = 5;

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    signal?.throwIfAborted();

    const response = await fetch(url, {
      ...requestOptions,
      signal: signal
        ? AbortSignal.any([signal, AbortSignal.timeout(240000)])
        : AbortSignal.timeout(240000),
    });

    if (response.status === 429 && attempt < maxRetries) {
      const retryAfter = response.headers.get("Retry-After");
      const seconds = Number(retryAfter);

      const delay =
        retryAfter !== null && Number.isFinite(seconds)
          ? Math.min(120, Math.max(5, seconds))
          : 30;

      await response.body?.cancel();

      onRetry({
        attempt: attempt + 1,
        maxRetries,
        delay,
      });

      await waitForRetry(delay * 1000, signal);
      continue;
    }

    const data = await response.json().catch(() => null);

    if (!response.ok) {
      throw new Error(
        typeof data?.detail === "string"
          ? data.detail
          : `Source analysis failed (HTTP ${response.status}).`,
      );
    }

    if (!data || typeof data !== "object" || !data.commit_sha) {
      throw new Error("Invalid source analysis response.");
    }

    return data;
  }

  throw new Error("Analysis worker remains busy. Please retry later.");
}
