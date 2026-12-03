import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import ThemeProvider from "./ThemeProvider";
import ThemeToggle from "../components/ThemeToggle";

afterEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
});

it("follows the system, persists only explicit preferences, and cleans up", () => {
  const remove = vi.fn();
  vi.stubGlobal("matchMedia", () => ({
    matches: true,
    addEventListener: vi.fn(),
    removeEventListener: remove,
  }));
  const { unmount } = render(
    <ThemeProvider>
      <ThemeToggle />
    </ThemeProvider>,
  );
  expect(document.documentElement.dataset.theme).toBe("dark");
  expect(localStorage.length).toBe(0);
  fireEvent.click(
    screen.getByRole("button", { name: "Switch to light theme" }),
  );
  expect(document.documentElement.dataset.theme).toBe("light");
  expect(localStorage.getItem("quantci-theme")).toBe("light");
  unmount();
  expect(remove).toHaveBeenCalledWith("change", expect.any(Function));
});

it("ignores invalid stored preferences", () => {
  localStorage.setItem("quantci-theme", "invalid");
  vi.stubGlobal("matchMedia", () => ({
    matches: false,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
  render(
    <ThemeProvider>
      <ThemeToggle />
    </ThemeProvider>,
  );
  expect(document.documentElement.dataset.theme).toBe("light");
});
