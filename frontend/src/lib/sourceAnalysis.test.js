import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { requestSourceAnalysis } from "./sourceAnalysis";

const url = "/api/v1/repositories/test/source-analysis";

const report = {
  commit_sha: "abc123",
  candidate_count: 10,
};

function response(status, body, headers = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json",
      ...headers,
    },
  });
}

describe("source analysis retry", () => {
  let fetchMock;

  beforeEach(() => {
    vi.useFakeTimers();
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.clearAllTimers();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("returns a successful analysis", async () => {
    fetchMock.mockResolvedValueOnce(response(200, report));

    await expect(requestSourceAnalysis(url)).resolves.toEqual(report);

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("retries when the worker is busy", async () => {
    fetchMock
      .mockResolvedValueOnce(
        response(429, { detail: "Busy" }, { "Retry-After": "5" }),
      )
      .mockResolvedValueOnce(response(200, report));

    const onRetry = vi.fn();
    const task = requestSourceAnalysis(url, {}, onRetry);

    await vi.advanceTimersByTimeAsync(5000);

    await expect(task).resolves.toEqual(report);

    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(onRetry).toHaveBeenCalledWith({
      attempt: 1,
      maxRetries: 5,
      delay: 5,
    });
  });

  it("stops after five retries", async () => {
    fetchMock.mockImplementation(async () =>
      response(429, { detail: "Busy" }, { "Retry-After": "5" }),
    );

    const task = requestSourceAnalysis(url);
    const assertion = expect(task).rejects.toThrow("Busy");

    await vi.advanceTimersByTimeAsync(25000);
    await assertion;

    expect(fetchMock).toHaveBeenCalledTimes(6);
  });

  it("does not retry unauthorized requests", async () => {
    fetchMock.mockResolvedValueOnce(response(401, { detail: "Unauthorized" }));

    await expect(requestSourceAnalysis(url)).rejects.toThrow("Unauthorized");

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("does not retry server failures", async () => {
    fetchMock.mockResolvedValueOnce(
      response(500, { detail: "Server failure" }),
    );

    await expect(requestSourceAnalysis(url)).rejects.toThrow("Server failure");

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("does not retry network failures", async () => {
    fetchMock.mockRejectedValueOnce(new Error("Network failure"));

    await expect(requestSourceAnalysis(url)).rejects.toThrow("Network failure");

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("rejects invalid analysis responses", async () => {
    fetchMock.mockResolvedValueOnce(response(200, {}));

    await expect(requestSourceAnalysis(url)).rejects.toThrow(
      "Invalid source analysis response",
    );
  });

  it("cancels pending retries", async () => {
    const controller = new AbortController();

    fetchMock.mockResolvedValueOnce(
      response(429, { detail: "Busy" }, { "Retry-After": "30" }),
    );

    const task = requestSourceAnalysis(url, {
      signal: controller.signal,
    });

    const assertion = expect(task).rejects.toMatchObject({
      name: "AbortError",
    });

    await vi.advanceTimersByTimeAsync(0);

    controller.abort();

    await assertion;
    await vi.advanceTimersByTimeAsync(30000);

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("uses the default retry delay when the header is missing", async () => {
    fetchMock
      .mockResolvedValueOnce(response(429, { detail: "Busy" }))
      .mockResolvedValueOnce(response(200, report));

    const onRetry = vi.fn();
    const task = requestSourceAnalysis(url, {}, onRetry);

    await vi.advanceTimersByTimeAsync(30000);

    await expect(task).resolves.toEqual(report);

    expect(onRetry).toHaveBeenCalledWith({
      attempt: 1,
      maxRetries: 5,
      delay: 30,
    });
  });
});
