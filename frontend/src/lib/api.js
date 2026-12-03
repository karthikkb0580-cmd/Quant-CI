export async function requestJson(
  path,
  { timeout = 45000, signal, ...options } = {},
) {
  const timeoutController = new AbortController();
  const timer = setTimeout(() => timeoutController.abort(), timeout);
  const requestSignal = signal
    ? AbortSignal.any([signal, timeoutController.signal])
    : timeoutController.signal;
  try {
    const response = await fetch(path, { ...options, signal: requestSignal });
    if (
      !(response.headers.get("content-type") || "").includes("application/json")
    )
      throw new Error(
        "The API did not return a valid response. Check that the backend is running.",
      );
    const data = await response.json();
    if (!response.ok) {
      const detail =
        typeof data.detail === "string"
          ? data.detail
          : Array.isArray(data.detail)
            ? data.detail
                .map(
                  (item) =>
                    `${item.loc?.slice(1).join(".") || "Request"}: ${item.msg}`,
                )
                .join("; ")
            : data.detail?.message || "The request could not be completed.";
      throw new Error(detail);
    }
    return data;
  } catch (error) {
    if (timeoutController.signal.aborted && !signal?.aborted)
      throw new Error("The request timed out. Please try again.", {
        cause: error,
      });
    if (error instanceof TypeError)
      throw new Error(
        "Unable to reach the backend. Check your connection and try again.",
        { cause: error },
      );
    throw error;
  } finally {
    clearTimeout(timer);
  }
}
