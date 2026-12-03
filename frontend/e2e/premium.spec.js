import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

for (const theme of ["dark", "light"]) {
  test(`${theme} theme is accessible and persists across routes and reload`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    await expect(page.locator(".quantum-core").first()).not.toHaveClass(
      /motion-active/,
    );
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    await page.screenshot({ path: `test-results/hero-${theme}.png` });
    await page.goto("/app/repositories");
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    await page.screenshot({
      path: `test-results/workspace-${theme}.png`,
      fullPage: true,
    });
    const next = theme === "dark" ? "light" : "dark";
    await page.getByRole("button", { name: `Switch to ${next} theme` }).click();
    await page.reload();
    await expect(page.locator("html")).toHaveAttribute("data-theme", next);
    expect(await page.evaluate(() => Object.keys(localStorage))).toEqual([
      "quantci-theme",
    ]);
  });
}

test("mobile navigation and dialogs work from the keyboard", async ({
  page,
}) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const menu = page.getByRole("button", {
    name: "Open navigation",
    exact: true,
  });
  await menu.click();
  await expect(
    page.getByRole("navigation", { name: "Mobile navigation", exact: true }),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(menu).toBeFocused();
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  await page.goto("/app/repositories");
  const drawer = page.getByRole("button", {
    name: "Open workspace navigation",
  });
  await drawer.click();
  await expect(page.getByRole("dialog")).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.keyboard.press("Escape");
  await expect(drawer).toBeFocused();
});

test("illustration, copy configuration and workflow controls have real behavior", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page
    .getByRole("slider", { name: /Illustrative execution budget/ })
    .fill("1");
  await expect(page.locator(".playground-explanation")).toContainText(
    "budget is infeasible",
  );
  await expect(page.locator(".playground-node.mandatory")).toHaveCount(2);
  await page.getByRole("button", { name: "Copy CI configuration" }).click();
  await expect(
    page.getByText("Copied configuration", { exact: true }),
  ).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain(
    "python -m integrations.quantci_ci.client",
  );
  await page.getByRole("button", { name: /05 Validate/ }).click();
  await expect(page.locator(".workflow-active")).toContainText(
    "Earn the right to run less.",
  );
});

test("cinematic resources stay off workspace routes and motion cleans up", async ({
  page,
}) => {
  const resources = [];
  const errors = [];
  page.on("request", (request) => resources.push(request.url()));
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/app/repositories");
  await expect(page.getByLabel("Owner credential")).toBeVisible();
  expect(
    resources.filter((url) =>
      /assets\/(gsap|ScrollTrigger|QuantumCore|Landing)-/.test(url),
    ),
  ).toEqual([]);
  await page.getByRole("link", { name: "QuantCI home" }).first().click();
  await expect(page.locator(".hero-visual .quantum-core")).toHaveClass(
    /motion-active/,
  );
  await page.locator(".landing-footer").scrollIntoViewIfNeeded();
  await expect(page.locator(".hero-visual .quantum-core")).not.toHaveClass(
    /motion-active/,
  );
  await page.locator(".nav-cta").click();
  await expect(page.getByLabel("Owner credential")).toBeVisible();
  await expect(page.locator(".pin-spacer")).toHaveCount(0);
  expect(errors).toEqual([]);
});
