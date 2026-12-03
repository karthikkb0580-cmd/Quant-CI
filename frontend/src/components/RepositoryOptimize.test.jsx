import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import RepositoryOptimize from "./RepositoryOptimize";

afterEach(cleanup);

it("uses user-supplied candidates and keeps discovery unverified", () => {
  const model = { optimize: vi.fn(), busy: false };
  render(<RepositoryOptimize model={model} />);
  fireEvent.change(screen.getByLabelText("Commit SHA"), {
    target: { value: "abcdef12" },
  });
  fireEvent.change(
    screen.getByLabelText("Estimated execution budget in seconds"),
    { target: { value: "0.005" } },
  );
  fireEvent.change(
    screen.getByLabelText("Candidate test identities, one per line"),
    { target: { value: "tests/test_a.py::test_a\n\n" } },
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Generate recommendation" }),
  );
  expect(model.optimize).toHaveBeenCalledWith({
    commit_sha: "abcdef12",
    budget_seconds: 0.005,
    discovery_complete: false,
    candidates: [{ canonical_id: "tests/test_a.py::test_a" }],
  });
});
