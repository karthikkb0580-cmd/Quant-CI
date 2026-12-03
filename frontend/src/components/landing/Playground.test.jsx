import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import Playground from "./Playground";

it("keeps the educational illustration separate from operational data", () => {
  const request = vi.spyOn(globalThis, "fetch");
  const { container } = render(<Playground />);
  expect(
    screen.getByText("Interactive illustration — not live repository results."),
  ).toBeVisible();
  const slider = screen.getByRole("slider", {
    name: /Illustrative execution budget/,
  });
  fireEvent.change(slider, { target: { value: "0" } });
  expect(screen.getByRole("status")).toHaveTextContent("budget is infeasible");
  expect(container.querySelectorAll(".mandatory")).toHaveLength(2);
  fireEvent.change(slider, { target: { value: "12" } });
  expect(screen.getByRole("status")).toHaveTextContent(
    "12 illustrative nodes selected",
  );
  expect(container.querySelectorAll(".unselected")).toHaveLength(0);
  expect(request).not.toHaveBeenCalled();
  request.mockRestore();
});
