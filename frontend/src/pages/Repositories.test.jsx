import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, test, vi } from "vitest";
import Repositories from "./Repositories";

afterEach(() => vi.unstubAllGlobals());

function renderAccess(enabled) {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ github_enabled: enabled }), {
        headers: { "Content-Type": "application/json" },
      }),
    ),
  );
  render(
    <MemoryRouter>
      <Repositories model={{ connected: false, busy: false, detail: null }} />
    </MemoryRouter>,
  );
}

test("unconfigured GitHub login leaves owner access available", async () => {
  renderAccess(false);
  await waitFor(() => expect(fetch).toHaveBeenCalled());
  expect(
    screen.queryByRole("button", { name: "Continue with GitHub" }),
  ).not.toBeInTheDocument();
  expect(screen.getByLabelText("Owner credential")).toBeEnabled();
  expect(
    screen.getByRole("button", { name: "Connect workspace" }),
  ).toBeEnabled();
});

test("configured GitHub login is available alongside owner access", async () => {
  renderAccess(true);
  expect(
    await screen.findByRole("button", { name: "Continue with GitHub" }),
  ).toBeEnabled();
  expect(screen.getByLabelText("Owner credential")).toBeEnabled();
});
