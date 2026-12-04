import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("liquid theme switch finishes in charcoal without losing form input", async ({
  page,
}) => {
  await page.emulateMedia({
    colorScheme: "light",
    reducedMotion: "no-preference",
  });
  await page.goto("/app/repositories");
  await page.getByLabel("Owner credential").fill("unsent-form-entry");
  await page.getByRole("button", { name: "Switch to dark theme" }).click();
  await expect(page.locator(".theme-wipe")).toBeAttached();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.locator(".theme-wipe")).toHaveCount(0);
  await expect(page.getByLabel("Owner credential")).toHaveValue(
    "unsent-form-entry",
  );
  await expect(page.locator("body")).toHaveCSS(
    "background-color",
    "rgb(32, 33, 37)",
  );
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.getByRole("button", { name: "Switch to light theme" }).click();
  await expect(page.locator(".theme-wipe")).toHaveCount(0);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});

test("3D has a usable fallback when WebGL is unavailable", async ({ page }) => {
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      return type === "webgl2" ? null : original.call(this, type, ...args);
    };
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.locator(".quantum-scene")).toHaveClass(/scene-fallback/);
  await expect(page.locator(".scene-static svg")).toBeVisible();
  await page.locator(".nav-cta").click();
  await expect(page.getByLabel("Owner credential")).toBeVisible();
});

for (const theme of ["dark", "light"]) {
  test(`${theme} theme is accessible and persists across routes and reload`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    await expect(page.locator(".quantum-scene")).toHaveClass(/scene-ready/);
    await expect(page.locator(".scene-canvas")).toHaveAttribute(
      "data-animating",
      "false",
    );
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    await page.screenshot({ path: `test-results/hero-${theme}.png` });
    await page.goto("/app/repositories");
    await expect(page.getByLabel("Owner credential")).toBeVisible();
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

test("minimal landing keeps setup and documentation reachable", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page
    .getByRole("link", { name: "How it works", exact: true })
    .first()
    .click();
  await expect(page.locator(".minimal-steps li")).toHaveCount(3);
  await expect(
    page.getByRole("heading", { name: "From history to action." }),
  ).toBeVisible();
  await expect(
    page
      .getByRole("navigation", { name: "Footer navigation" })
      .getByRole("link", { name: "Docs" }),
  ).toHaveAttribute("href", /README\.md$/);
  await page
    .getByRole("link", { name: "Connect repository", exact: true })
    .click();
  await expect(page.getByLabel("Owner credential")).toBeVisible();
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
      /assets\/(gsap|ScrollTrigger|QuantumScene|quantumSceneEngine|Landing)-/.test(
        url,
      ),
    ),
  ).toEqual([]);
  await page.getByRole("link", { name: "QuantCI home" }).first().click();
  await expect(page.locator(".scene-canvas")).toHaveAttribute(
    "data-animating",
    "true",
  );
  await page.evaluate(() => window.scrollTo(0, 300));
  await expect
    .poll(async () =>
      Number(
        await page
          .locator(".scene-canvas")
          .getAttribute("data-scroll-progress"),
      ),
    )
    .toBeGreaterThan(0.2);
  await page.screenshot({ path: "test-results/processor-scrolled.png" });
  await page.setViewportSize({ width: 1440, height: 700 });
  await page.locator(".landing-footer").scrollIntoViewIfNeeded();
  await expect(page.locator(".scene-canvas")).toHaveAttribute(
    "data-animating",
    "false",
  );
  await page.locator(".nav-cta").click();
  await expect(page.getByLabel("Owner credential")).toBeVisible();
  await expect(page.locator(".pin-spacer")).toHaveCount(0);
  expect(errors).toEqual([]);
});
