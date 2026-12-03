import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import useOptimizer from "./useOptimizer";

afterEach(() => vi.unstubAllGlobals());
const json = (data) => ({
  ok: true,
  headers: new Headers({ "Content-Type": "application/json" }),
  json: async () => data,
});

it("ignores a late optimization response after changing candidate sources", async () => {
  let resolve;
  vi.stubGlobal(
    "fetch",
    vi.fn(
      () =>
        new Promise((done) => {
          resolve = done;
        }),
    ),
  );
  const { result } = renderHook(() => useOptimizer());
  let request;
  act(() => {
    result.current.loadCsv({
      name: "uploaded",
      candidates: [{ test_id: "a", estimated_duration: 1, risk_score: 0.5 }],
    });
  });
  act(() => {
    request = result.current.optimize();
  });
  act(() => result.current.changeMode("manual"));
  await act(async () => {
    resolve(
      json({
        tests: [{ test_id: "old", estimated_duration: 1, risk_score: 1 }],
      }),
    );
    await request;
  });
  expect(result.current.mode).toBe("manual");
  expect(result.current.result).toBeNull();
  expect(result.current.candidates).toEqual([]);
  expect(result.current.busy).toBe("");
});

it("sends a fractional budget and invalidates results when the budget changes", async () => {
  const fetch = vi.fn().mockResolvedValue(
    json({
      selected_tests: ["a"],
      selected_count: 1,
      estimated_duration_seconds: 0.005,
    }),
  );
  vi.stubGlobal("fetch", fetch);
  const { result } = renderHook(() => useOptimizer());
  act(() =>
    result.current.loadCsv({
      name: "mine",
      candidates: [
        { test_id: "a", estimated_duration: 0.005, risk_score: 0.7 },
      ],
    }),
  );
  act(() => result.current.changeBudget(100));
  await act(async () => result.current.optimize());
  expect(JSON.parse(fetch.mock.calls[0][1].body).budget_seconds).toBe(0.005);
  expect(result.current.result.selected_count).toBe(1);
  act(() => result.current.changeBudget(10));
  expect(result.current.result).toBeNull();
});

it("displays network errors without retaining a busy state", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("network")));
  const { result } = renderHook(() => useOptimizer());
  act(() =>
    result.current.loadCsv({
      name: "uploaded",
      candidates: [{ test_id: "a", estimated_duration: 1, risk_score: 0.5 }],
    }),
  );
  await act(async () => result.current.optimize());
  await waitFor(() =>
    expect(result.current.error).toContain("Unable to reach"),
  );
  expect(result.current.busy).toBe("");
});
