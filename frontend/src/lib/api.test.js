import { afterEach, expect, it, vi } from "vitest";
import { requestJson } from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});
it("explains an HTML response from a missing API", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      headers: new Headers({ "Content-Type": "text/html" }),
    }),
  );
  await expect(requestJson("/api/test")).rejects.toThrow("backend is running");
});
it("turns structured validation errors into readable messages", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: false,
      headers: new Headers({ "Content-Type": "application/json" }),
      json: async () => ({
        detail: [{ loc: ["body", "budget_seconds"], msg: "Must be positive" }],
      }),
    }),
  );
  await expect(requestJson("/api/test")).rejects.toThrow(
    "budget_seconds: Must be positive",
  );
});
it("aborts a stalled request with a useful timeout", async () => {
  vi.useFakeTimers();
  vi.stubGlobal(
    "fetch",
    vi.fn(
      (_url, { signal }) =>
        new Promise((_resolve, reject) =>
          signal.addEventListener("abort", () =>
            reject(new DOMException("Aborted", "AbortError")),
          ),
        ),
    ),
  );
  const check = expect(
    requestJson("/api/test", { timeout: 10 }),
  ).rejects.toThrow("timed out");
  await vi.advanceTimersByTimeAsync(11);
  await check;
});
