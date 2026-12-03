import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { cleanup } from "@testing-library/react";
import CollectionPanel from "./CollectionPanel";

afterEach(cleanup);
const modelFor = (items = []) => ({
  detail: { repository: { id: "repository" }, collections: { items } },
  collect: vi.fn(),
  resumeCollection: vi.fn(),
  cancelCollection: vi.fn(),
  open: vi.fn(),
  busy: false,
});
const job = (values = {}) => ({
  id: "job",
  status: "completed",
  summary: {},
  created_at: "2026-12-01T00:00:00Z",
  updated_at: "2026-12-01T00:00:00Z",
  ...values,
});

it("shows an empty state without invented collection metrics", () => {
  render(<CollectionPanel model={modelFor()} />);
  expect(screen.getByRole("heading")).toHaveTextContent(
    "Waiting for historical collection",
  );
  expect(screen.queryByText("Processed artifacts")).not.toBeInTheDocument();
});

it("distinguishes unavailable values from an observed zero", () => {
  render(
    <CollectionPanel
      model={modelFor([job({ summary: { discovered_runs: 0 } })])}
    />,
  );
  expect(screen.getByText("0")).toBeVisible();
  expect(screen.getAllByText("Unavailable")).toHaveLength(3);
});

it("submits real collection options and clears the token", () => {
  const model = modelFor();
  render(<CollectionPanel model={model} />);
  fireEvent.change(screen.getByLabelText(/GitHub read-only token/), {
    target: { value: "temporary-token" },
  });
  fireEvent.change(screen.getByLabelText("History window in days"), {
    target: { value: "7" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Collect history" }));
  expect(model.collect).toHaveBeenCalledWith({
    history_days: 7,
    dry_run: false,
    github_token: "temporary-token",
  });
  expect(screen.getByLabelText(/GitHub read-only token/)).toHaveValue("");
});

it("offers cancellation during collection and prevents overlapping requests", () => {
  const model = modelFor([job({ status: "collecting" })]);
  render(<CollectionPanel model={model} />);
  expect(
    screen.getByRole("button", { name: "Collect history" }),
  ).toBeDisabled();
  fireEvent.click(screen.getByRole("button", { name: "Cancel collection" }));
  expect(model.cancelCollection).toHaveBeenCalledWith("job");
});

it("explains collection failures and supports persistent checkpoint recovery", () => {
  const model = modelFor([
    job({ status: "temporarily_unavailable", error_code: "rate_limited" }),
  ]);
  render(<CollectionPanel model={model} />);
  expect(screen.getByRole("alert")).toHaveTextContent("rate limited");
  fireEvent.click(screen.getByRole("button", { name: "Resume checkpoint" }));
  expect(model.resumeCollection).toHaveBeenCalledWith("job", "");
});
