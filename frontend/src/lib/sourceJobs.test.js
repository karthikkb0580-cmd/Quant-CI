import { afterEach, describe, expect, it, vi } from "vitest";
import {
  createSourceJobClient,
  isActiveSourceJob,
  sourceJobMessage,
} from "./sourceJobs";

function response(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json",
    },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("source job lifecycle", () => {
  it.each(["queued", "running"])("recognizes active status %s", (status) => {
    expect(isActiveSourceJob({ status })).toBe(true);
  });

  it.each(["completed", "failed", "cancelled"])(
    "recognizes terminal status %s",
    (status) => {
      expect(isActiveSourceJob({ status })).toBe(false);
    },
  );

  it("handles missing jobs", () => {
    expect(isActiveSourceJob(null)).toBe(false);
    expect(sourceJobMessage(null)).toBe("");
  });

  it("displays queued status", () => {
    expect(sourceJobMessage({ status: "queued", attempts: 0 })).toContain(
      "Waiting",
    );
  });

  it("displays retry status", () => {
    expect(sourceJobMessage({ status: "queued", attempts: 1 })).toContain(
      "retry",
    );
  });

  it("displays running attempts", () => {
    expect(
      sourceJobMessage({
        status: "running",
        attempts: 2,
        max_attempts: 3,
      }),
    ).toContain("2/3");
  });

  it("displays cancellation request", () => {
    expect(
      sourceJobMessage({
        status: "running",
        cancel_requested: true,
      }),
    ).toContain("Cancellation requested");
  });

  it("displays failure reason", () => {
    expect(
      sourceJobMessage({
        status: "failed",
        error_code: "analysis_timeout",
      }),
    ).toContain("analysis timeout");
  });
});

describe("source job API client", () => {
  it("submits a persistent job", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(response({ id: "job-1", status: "queued" }, 202));

    vi.stubGlobal("fetch", fetchMock);

    const client = createSourceJobClient("repo-1");

    expect(await client.submit()).toEqual({
      id: "job-1",
      status: "queued",
    });

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/repositories/repo-1/source-jobs",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("retrieves the latest job", async () => {
    const job = { id: "job-1", status: "running" };

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(response({ items: [job] })),
    );

    const client = createSourceJobClient("repo-1");

    expect(await client.latest()).toEqual(job);
  });

  it("handles empty job history", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({ items: [] })));

    expect(await createSourceJobClient("repo-1").latest()).toBeNull();
  });

  it("rejects invalid history responses", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({})));

    await expect(createSourceJobClient("repo-1").latest()).rejects.toThrow(
      "Invalid source job history response",
    );
  });

  it("retrieves job status", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(response({ id: "job-1", status: "completed" }));

    vi.stubGlobal("fetch", fetchMock);

    const client = createSourceJobClient("repo-1");

    expect((await client.status("job-1")).status).toBe("completed");

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/repositories/repo-1/source-jobs/job-1",
      expect.objectContaining({ method: "GET" }),
    );
  });

  it("cancels a job", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(response({ status: "cancelled" }));

    vi.stubGlobal("fetch", fetchMock);

    const client = createSourceJobClient("repo-1");

    expect((await client.cancel("job-1")).status).toBe("cancelled");

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/repositories/repo-1/source-jobs/job-1/cancel",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("retrieves the completed report", async () => {
    const report = { commit_sha: "a".repeat(40) };

    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response(report)));

    expect(await createSourceJobClient("repo-1").report()).toEqual(report);
  });

  it("preserves authorization headers", async () => {
    const fetchMock = vi.fn().mockResolvedValue(response({ items: [] }));

    vi.stubGlobal("fetch", fetchMock);

    const client = createSourceJobClient("repo-1", {
      Authorization: "Bearer test-token",
    });

    await client.latest();

    expect(fetchMock).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        headers: {
          Authorization: "Bearer test-token",
        },
        credentials: "same-origin",
      }),
    );
  });

  it("rejects unauthorized requests", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(response({ detail: "Unauthorized" }, 401)),
    );

    await expect(createSourceJobClient("repo-1").latest()).rejects.toThrow(
      "Unauthorized",
    );
  });
});
