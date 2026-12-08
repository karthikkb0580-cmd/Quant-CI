import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, test, vi } from "vitest";
import userEvent from "@testing-library/user-event";
import Repositories from "./Repositories";

afterEach(() => vi.unstubAllGlobals());

function renderAccess(enabled, route = "/app/repositories", model = {}) {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ github_enabled: enabled }), {
        headers: { "Content-Type": "application/json" },
      }),
    ),
  );
  render(
    <MemoryRouter initialEntries={[route]}>
      <Repositories
        model={{
          connected: false,
          busy: false,
          detail: null,
          repositories: [],
          ...model,
        }}
      />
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

test("History and Shadow remain discoverable before authentication", async () => {
  renderAccess(false);
  const user = userEvent.setup();
  await user.click(
    screen.getByRole("button", { name: "History", exact: true }),
  );
  expect(
    screen.getByRole("heading", { level: 1, name: "History" }),
  ).toBeVisible();
  expect(
    screen.getByRole("region", { name: "History setup" }),
  ).toHaveTextContent("CI runs and test outcomes");
  await user.click(screen.getByRole("button", { name: "Shadow", exact: true }));
  expect(
    screen.getByRole("heading", { level: 1, name: "Shadow evaluation" }),
  ).toBeVisible();
  expect(
    screen.getByRole("region", { name: "Shadow evaluation setup" }),
  ).toHaveTextContent(
    "Source analysis alone does not produce shadow evaluations",
  );
  expect(screen.getByLabelText("Owner credential")).toBeVisible();
});

test.each(["History", "Shadow"])(
  "%s explains missing repository after authentication",
  (section) => {
    renderAccess(false, `/app/repositories?tab=${section}`, {
      connected: true,
    });
    expect(
      screen.getByRole("heading", { name: "Register your first repository" }),
    ).toBeVisible();
    expect(
      screen.getByRole("heading", { name: "Register a repository" }),
    ).toBeVisible();
    expect(screen.queryByText("0.0%")).not.toBeInTheDocument();
  },
);

test("configured GitHub login is available alongside owner access", async () => {
  renderAccess(true);
  expect(
    await screen.findByRole("button", { name: "Continue with GitHub" }),
  ).toBeEnabled();
  expect(screen.getByLabelText("Owner credential")).toBeEnabled();
});
