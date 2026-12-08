import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import useRepositories from "./useRepositories";
import { requestJson } from "../lib/api";

vi.mock("../lib/api", () => ({ requestJson: vi.fn() }));
vi.mock("./useSourceJob", () => ({ default: () => ({ report: null }) }));

beforeEach(() => {
  vi.clearAllMocks();
  requestJson.mockImplementation(async (path) => {
    if (path === "/api/v1/auth/session") return { authenticated: false };
    if (path === "/api/v1/repositories/first") return { id: "first" };
    return { items: [] };
  });
});

it("clears the previous repository when a different repository fails to load", async () => {
  const { result } = renderHook(() => useRepositories());
  await waitFor(() => expect(result.current.busy).toBe(false));
  await act(async () => result.current.open("first"));
  expect(result.current.detail.repository.id).toBe("first");
  requestJson.mockRejectedValue(new Error("Repository unavailable"));
  await act(async () => result.current.open("second"));
  expect(result.current.detail).toBeNull();
  expect(result.current.error).toBe("Repository unavailable");
});

it("retains current repository data when its refresh fails", async () => {
  const { result } = renderHook(() => useRepositories());
  await waitFor(() => expect(result.current.busy).toBe(false));
  await act(async () => result.current.open("first"));
  requestJson.mockRejectedValue(new Error("Refresh unavailable"));
  await act(async () => result.current.open("first"));
  expect(result.current.detail.repository.id).toBe("first");
  expect(result.current.error).toBe("Refresh unavailable");
});
