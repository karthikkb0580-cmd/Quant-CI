import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import useSourceJob from "./useSourceJob";
import { createSourceJobClient } from "../lib/sourceJobs";

vi.mock("../lib/sourceJobs", async (importOriginal) => {
  const original = await importOriginal();

  return {
    ...original,
    createSourceJobClient: vi.fn(),
  };
});

describe("persistent source job polling", () => {
  let client;

  beforeEach(() => {
    vi.useFakeTimers();

    client = {
      latest: vi.fn(),
      report: vi.fn(),
    };

    createSourceJobClient.mockReturnValue(client);
  });

  afterEach(() => {
    vi.clearAllTimers();
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  async function advance(milliseconds = 0) {
    await act(async () => {
      await vi.advanceTimersByTimeAsync(milliseconds);
    });
  }

  it("does not poll without a repository", async () => {
    renderHook(() => useSourceJob(null, "", 0));

    await advance();

    expect(client.latest).not.toHaveBeenCalled();
  });

  it("restores an existing queued job", async () => {
    client.latest.mockResolvedValue({
      id: "job-1",
      status: "queued",
    });

    const { result } = renderHook(() => useSourceJob("repo-1", "", 0));

    await advance();

    expect(result.current.job.status).toBe("queued");
    expect(result.current.loading).toBe(false);
  });

  it("polls running jobs until completion", async () => {
    const report = { commit_sha: "a".repeat(40) };

    client.latest
      .mockResolvedValueOnce({ status: "queued" })
      .mockResolvedValueOnce({ status: "running" })
      .mockResolvedValueOnce({ status: "completed" });

    client.report.mockResolvedValue(report);

    const { result } = renderHook(() => useSourceJob("repo-1", "", 0));

    await advance();

    expect(result.current.job.status).toBe("queued");

    await advance(3000);

    expect(result.current.job.status).toBe("running");

    await advance(3000);

    expect(result.current.job.status).toBe("completed");
    expect(result.current.report).toEqual(report);

    await advance(30000);

    expect(client.latest).toHaveBeenCalledTimes(3);
  });

  it("stops polling failed jobs", async () => {
    client.latest.mockResolvedValue({ status: "failed" });

    const { result } = renderHook(() => useSourceJob("repo-1", "", 0));

    await advance();
    await advance(30000);

    expect(result.current.job.status).toBe("failed");
    expect(client.latest).toHaveBeenCalledTimes(1);
  });

  it("stops polling cancelled jobs", async () => {
    client.latest.mockResolvedValue({ status: "cancelled" });

    const { result } = renderHook(() => useSourceJob("repo-1", "", 0));

    await advance();
    await advance(30000);

    expect(result.current.job.status).toBe("cancelled");
    expect(client.latest).toHaveBeenCalledTimes(1);
  });

  it("recovers from a temporary network failure", async () => {
    client.latest
      .mockRejectedValueOnce(new Error("Network unavailable"))
      .mockResolvedValueOnce({ status: "running" });

    const { result } = renderHook(() => useSourceJob("repo-1", "", 0));

    await advance();

    expect(result.current.error).toBe("Network unavailable");

    await advance(6000);

    expect(result.current.job.status).toBe("running");
    expect(result.current.error).toBe("");
  });

  it("stops polling after unmounting", async () => {
    client.latest.mockResolvedValue({ status: "running" });

    const { unmount } = renderHook(() => useSourceJob("repo-1", "", 0));

    await advance();

    unmount();

    await advance(30000);

    expect(client.latest).toHaveBeenCalledTimes(1);
  });

  it("refreshes when the refresh key changes", async () => {
    client.latest
      .mockResolvedValueOnce(null)
      .mockResolvedValueOnce({ status: "queued" });

    const { result, rerender } = renderHook(
      ({ refreshKey }) => useSourceJob("repo-1", "", refreshKey),
      {
        initialProps: { refreshKey: 0 },
      },
    );

    await advance();

    expect(result.current.job).toBeNull();

    rerender({ refreshKey: 1 });

    await advance();

    expect(result.current.job.status).toBe("queued");
  });

  it("rejects missing completed reports", async () => {
    client.latest.mockResolvedValue({ status: "completed" });
    client.report.mockResolvedValue(null);

    const { result } = renderHook(() => useSourceJob("repo-1", "", 0));

    await advance();

    expect(result.current.error).toBe(
      "Completed analysis report is unavailable.",
    );
  });
});
