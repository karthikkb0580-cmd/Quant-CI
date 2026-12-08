import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";

for (const width of [320, 1440]) {
  test(`History and Shadow navigation works without a repository at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/app/projects");
    await expect(page.getByRole("heading", { level: 1 })).toContainText(
      "Bring your own test context.",
    );
    const menu = page.getByRole("button", {
      name: "Open workspace navigation",
      exact: true,
    });
    if (await menu.isVisible()) await menu.click();
    await page.getByRole("link", { name: "History", exact: true }).click();
    await expect(
      page.getByRole("heading", { level: 1, name: "History", exact: true }),
    ).toBeVisible();
    await expect(
      page.getByRole("region", { name: "History setup" }),
    ).toContainText("CI runs and test outcomes");
    await page.getByRole("button", { name: "Shadow", exact: true }).click();
    await expect(page).toHaveURL(/tab=Shadow/);
    await page.reload();
    await expect(
      page.getByRole("heading", {
        level: 1,
        name: "Shadow evaluation",
        exact: true,
      }),
    ).toBeVisible();
    await expect(page.getByLabel("Owner credential")).toBeVisible();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  });
}

for (const width of [320, 1440]) {
  test(`repository onboarding is accessible at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/app/repositories");
    await expect(
      page.getByRole("heading", { name: "Repositories", exact: true }),
    ).toBeVisible();
    await expect(page.getByLabel("Owner credential")).toHaveAttribute(
      "type",
      "password",
    );
    await page.getByText("First time setting up QuantCI?").click();
    await expect(
      page.getByText(
        'python -m backend.app.continuous.provision --name "My workspace"',
      ),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    await page.screenshot({
      path: `test-results/repositories-${width}.png`,
      fullPage: true,
    });
    await page.getByLabel("Owner credential").fill("invalid-owner-credential");
    await page.getByRole("button", { name: "Connect workspace" }).click();
    await expect(page.getByRole("alert")).toBeVisible();
    await expect(page.getByLabel("Owner credential")).toHaveValue("");
    expect(await page.evaluate(() => localStorage.length)).toBe(0);
  });
}

test("register, inspect, configure and revoke with mocked GitHub discovery", async ({
  page,
}) => {
  test.skip(
    !process.env.QUANTCI_BROWSER_SESSION,
    "Requires the isolated PostgreSQL browser preview",
  );
  const { token } = JSON.parse(
    readFileSync(process.env.QUANTCI_BROWSER_SESSION, "utf8"),
  );
  await page.route("**/api/v1/repositories/connect", async (route) => {
    const response = await route.fetch({
      url: route.request().url().replace("/connect", ""),
    });
    await route.fulfill({ response });
  });
  await page.route("**/api/v1/repositories/*/collections", async (route) => {
    if (route.request().method() === "POST")
      await route.fulfill({ status: 202, json: { status: "queued" } });
    else await route.continue();
  });
  await page.goto("/app/repositories");
  await page.getByLabel("Owner credential").fill(token);
  await page.getByRole("button", { name: "Connect workspace" }).click();
  await expect(
    page.getByRole("heading", { name: "Register a repository" }),
  ).toBeVisible();
  await page
    .getByLabel("GitHub repository URL")
    .fill(`https://github.com/quantci-verification/sample-${Date.now()}`);
  await page
    .getByRole("button", { name: "Register repository", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "collecting data" }),
  ).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.getByRole("button", { name: "History", exact: true }).click();
  await expect(
    page.getByText("No CI reports yet. Connect the workflow in Integration."),
  ).toBeVisible();
  const selector = page.getByLabel("Selected repository");
  const repositoryId = await selector.inputValue();
  await selector.selectOption("");
  await expect(
    page.getByRole("heading", { level: 1, name: "History", exact: true }),
  ).toBeVisible();
  await selector.selectOption(repositoryId);
  await expect(page).toHaveURL(/tab=History/);
  await expect(
    page.getByText("No CI reports yet. Connect the workflow in Integration."),
  ).toBeVisible();
  await page.getByRole("button", { name: "Readiness", exact: true }).click();
  await expect(
    page
      .locator(".readiness-label")
      .getByText("More evidence required", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Missing prerequisites" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Shadow", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Waiting for matched outcomes." }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Recommendations", exact: true })
    .click();
  await page.getByLabel("Commit SHA", { exact: true }).fill("abcdef1");
  await page.getByLabel("Estimated execution budget in seconds").fill("10");
  await page
    .getByLabel("Candidate test identities, one per line")
    .fill("tests/test_auth.py::test_login");
  await page
    .getByRole("button", { name: "Generate recommendation", exact: true })
    .click();
  await expect(page.locator(".repository-recommendation")).toHaveCount(1);
  await page.locator(".repository-recommendation summary").click();
  await expect(page.locator(".repository-recommendation")).toContainText(
    "full",
  );
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.getByRole("button", { name: "Integration", exact: true }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download workflow" }).click();
  expect((await download).suggestedFilename()).toBe("quantci.yml");
  await page
    .getByRole("button", { name: "Create integration credential" })
    .click();
  await expect(page.getByLabel("Copy this secret now")).toHaveValue(/^qc_/);
  await page.getByRole("button", { name: "I saved it" }).click();
  await page.getByRole("button", { name: "Revoke", exact: true }).click();
  await page
    .getByRole("dialog", { name: "Revoke integration credential?" })
    .getByRole("button", { name: "Confirm", exact: true })
    .click();
  await expect(page.getByText("Revoked", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await expect(
    page.getByRole("option", { name: /Selective execution/ }),
  ).toBeDisabled();
  await page
    .getByLabel("Mandatory pytest node IDs, one per line")
    .fill("tests/test_auth.py::test_login");
  await page.getByRole("button", { name: "Save execution policy" }).click();
  await expect(
    page.getByText('"tests/test_auth.py::test_login"', { exact: false }),
  ).toBeAttached();
  for (const width of [320, 1440]) {
    await page.setViewportSize({ width, height: 1000 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  }
  await page.getByRole("button", { name: "Overview", exact: true }).click();
  await page.screenshot({
    path: "test-results/repository-overview.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Disconnect", exact: true }).click();
  await expect(page.getByLabel("Owner credential")).toHaveValue("");
});
