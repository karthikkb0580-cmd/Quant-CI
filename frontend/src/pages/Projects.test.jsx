import {
  act,
  render,
  screen,
  fireEvent,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import Projects from "./Projects";
import useProjectReview from "../hooks/useProjectReview";

vi.mock("../components/ProjectReport", () => ({
  default: ({ sourceName }) => <div>{sourceName}</div>,
}));
afterEach(() => vi.unstubAllGlobals());

it("removes an earlier report when a new analysis fails", async () => {
  let review;
  function Harness() {
    review = useProjectReview();
    return (
      <MemoryRouter>
        <Projects optimizer={{}} review={review} />
      </MemoryRouter>
    );
  }
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("network")));
  render(<Harness />);
  act(() =>
    review.accept({
      upload: { upload_id: "first", label: "previous.py" },
      data: {},
    }),
  );
  expect(screen.getByText("previous.py")).toBeVisible();
  fireEvent.change(screen.getByLabelText("Public GitHub URL"), {
    target: { value: "https://github.com/example/new" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Inspect repository" }));
  await waitFor(() =>
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Unable to reach the backend",
    ),
  );
  expect(screen.queryByText("previous.py")).not.toBeInTheDocument();
  expect(review.report).toBeNull();
});
