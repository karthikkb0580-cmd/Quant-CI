import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("landing storytelling, scrolling, navigation and accessibility", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (message) => {
    if (["error", "warning"].includes(message.type()))
      errors.push(message.text());
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    "Run smarter.",
  );
  await expect(
    page.getByText("Connect your first repository.", { exact: false }),
  ).toBeVisible();
  await expect(page.locator(".evaluation-demo")).toHaveCount(0);
  await expect(
    page.getByText(/ActiveMQ|HBase|706,691|QuantCI 2.0/),
  ).toHaveCount(0);
  await page.locator(".landing-footer").scrollIntoViewIfNeeded();
  await expect(page.locator(".landing-footer")).toBeVisible();
  await expect
    .poll(() =>
      page
        .locator("[data-reveal]")
        .evaluateAll((elements) =>
          elements.every(
            (element) => getComputedStyle(element).opacity === "1",
          ),
        ),
    )
    .toBe(true);
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
  await page.screenshot({
    path: "test-results/landing-desktop.png",
    fullPage: true,
  });
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page
    .getByRole("link", { name: "Launch Workspace", exact: true })
    .first()
    .click();
  await expect(page).toHaveURL(/\/app\/repositories/);
  await expect(page.getByLabel("Owner credential")).toBeVisible();
  expect(errors).toEqual([]);
});

for (const width of [320, 768, 1024, 1440]) {
  test(`responsive navigation and no page overflow at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBe(true);
    await page.locator(".landing-footer").scrollIntoViewIfNeeded();
    if (width === 320) {
      await page.evaluate(() =>
        window.scrollTo({ top: 0, behavior: "instant" }),
      );
      await page.screenshot({
        path: "test-results/landing-mobile.png",
        fullPage: true,
      });
    }
    await page.goto("/app/projects");
    if (width <= 900)
      await page
        .getByRole("button", { name: "Open workspace navigation" })
        .click();
    await expect(
      page
        .getByRole("navigation", {
          name:
            width <= 900
              ? "Mobile workspace navigation"
              : "Workspace navigation",
          exact: true,
        })
        .getByRole("link", { name: "Manual optimizer", exact: true }),
    ).toBeVisible();
    if (width <= 900) await page.keyboard.press("Escape");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBe(true);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  });
}

test("manual fractional budgets, validation and stale result reset", async ({
  page,
}) => {
  await page.goto("/app/optimize");
  await page.getByRole("button", { name: "Add test" }).click();
  await page.getByRole("button", { name: "Run optimization" }).click();
  await expect(page.getByRole("alert")).toContainText("identifier");
  await page.getByLabel("Test 1 identifier").fill("tiny");
  await page.getByLabel("Test 1 risk score").fill("0.9");
  await page.getByLabel("Test 1 duration in seconds").fill("0.005");
  await page.getByRole("slider", { name: "Time budget" }).fill("100");
  const responsePromise = page.waitForResponse((response) =>
    response.url().endsWith("/api/optimization/select"),
  );
  await page.getByRole("button", { name: "Run optimization" }).click();
  const response = await responsePromise;
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(body.selected_tests).toEqual(["tiny"]);
  expect(body.estimated_duration_seconds).toBeLessThanOrEqual(0.005);
  await expect(page.locator(".selection-state")).toHaveText("Selected");
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.getByRole("slider", { name: "Time budget" }).fill("10");
  await expect(page.locator(".selection-state")).toHaveText("Not evaluated");
  await page.getByRole("button", { name: "Run optimization" }).click();
  await expect(page.locator(".selection-state")).toHaveText("Skipped");
});

test("legacy historical query cannot preload research data", async ({
  page,
}) => {
  await page.goto("/app/optimize?mode=historical");
  await expect(
    page.getByText("No candidates yet. Add a test to get started."),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "Load history" })).toHaveCount(
    0,
  );
  await expect(page.getByText(/ActiveMQ|HBase/)).toHaveCount(0);
});

test("displayed selection totals match a hand-calculated example", async ({
  page,
}) => {
  await page.goto("/app/optimize");
  const candidates = [
    { id: "fast-risk", risk: "0.9", duration: "2" },
    { id: "medium-risk", risk: "0.8", duration: "3" },
    { id: "slow-risk", risk: "0.5", duration: "5" },
  ];
  for (const [index, candidate] of candidates.entries()) {
    await page.getByRole("button", { name: "Add test" }).click();
    await page
      .getByLabel(`Test ${index + 1} identifier`, { exact: true })
      .fill(candidate.id);
    await page.getByLabel(`Test ${index + 1} risk score`).fill(candidate.risk);
    await page
      .getByLabel(`Test ${index + 1} duration in seconds`)
      .fill(candidate.duration);
  }
  await page.getByRole("slider", { name: "Time budget" }).fill("50");
  const pending = page.waitForResponse((response) =>
    response.url().endsWith("/api/optimization/select"),
  );
  await page.getByRole("button", { name: "Run optimization" }).click();
  const response = await pending;
  expect(response.status()).toBe(200);
  expect(await response.json()).toMatchObject({
    selected_tests: ["fast-risk", "medium-risk"],
    selected_count: 2,
    total_candidates: 3,
    estimated_duration_seconds: 5,
    budget_seconds: 5,
    budget_utilization: 1,
  });
  await expect(page.locator(".optimizer-stats > div > strong")).toHaveText([
    "3",
    "10 s",
    "5 s",
    "50.0%",
  ]);
  await expect(page.locator(".selection-state")).toHaveText([
    "Selected",
    "Selected",
    "Skipped",
  ]);
  await expect(page.locator(".result-confirmation")).toContainText(
    "100.0% of your budget used",
  );
});

test("CSV import keeps project boundaries through optimization", async ({
  page,
}) => {
  await page.goto("/app/projects");
  await page.getByLabel("History CSV", { exact: true }).setInputFiles({
    name: "history.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      "project,run_id,timestamp,commit_sha,changed_files_text,test_id,failed,duration_seconds\nalpha,1,2026-01-01T00:00:00Z,abcdef1,src/a.py,alpha-test,1,0.005\nbeta,1,2026-01-01T00:00:00Z,abcdef1,src/b.py,beta-test,0,0.01\n",
    ),
  });
  await page.getByRole("button", { name: "Preview history" }).click();
  await expect(
    page.getByRole("heading", { name: "History ready" }),
  ).toBeVisible();
  await page.getByLabel("Project to optimize").selectOption("1");
  await page.getByRole("button", { name: "Use project in optimizer" }).click();
  await expect(
    page.getByLabel("Test 1 identifier", { exact: true }),
  ).toHaveValue("beta-test");
  await page.getByRole("slider", { name: "Time budget" }).fill("100");
  await page.getByRole("button", { name: "Run optimization" }).click();
  await expect(page.locator(".selection-state")).toHaveText("Selected");
  await expect(page.locator("tbody tr")).toHaveCount(1);
});

test("GitHub import reports invalid URLs cleanly", async ({ page }) => {
  await page.goto("/app/projects");
  await page
    .getByLabel("Public GitHub URL")
    .fill("https://example.com/repository");
  await page
    .getByRole("button", { name: "Inspect repository", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText(/github/i);
  await expect(
    page.getByRole("button", { name: "Inspect repository", exact: true }),
  ).toBeEnabled();
});

test("direct workspace reload and unknown APIs preserve correct responses", async ({
  page,
  request,
}) => {
  await page.goto("/app/projects");
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Bring your own test context." }),
  ).toBeVisible();
  const missing = await request.get("/api/v1/does-not-exist");
  expect(missing.status()).toBe(404);
  expect(missing.headers()["content-type"]).toContain("application/json");
});
