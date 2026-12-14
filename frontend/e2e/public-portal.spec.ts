import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const mocking = ["1", "true"].includes((process.env.NEXT_PUBLIC_API_MOCKING ?? "").toLowerCase());

test("public portal presents the LDA corpus without staff controls", async ({ page }) => {
  await page.goto("/public");

  await expect(
    page.getByRole("heading", { level: 1, name: "Ask LDA about public services" }),
  ).toBeVisible();
  const topics = page.getByRole("heading", { level: 2 });
  await expect(topics.filter({ hasText: "One Window application forms" })).toBeVisible();
  await expect(topics.filter({ hasText: "Building and zoning rules" })).toBeVisible();
  await expect(topics.filter({ hasText: "Lahore Master Plan and land use" })).toBeVisible();
  await expect(topics.filter({ hasText: "Public notices, tenders and downloads" })).toBeVisible();
  await expect(page.getByRole("link", { name: /admin/i })).toHaveCount(0);
  await expect(page.getByRole("link", { name: /review/i })).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Privacy & model notice" })).toBeVisible();
});

test("public portal reaches the assistant when the flag is on", async ({ page }) => {
  test.skip(!mocking, "mock-mode config enables public chat");
  await page.goto("/public");
  await page.getByRole("link", { name: "Open the assistant" }).click();
  await expect(page).toHaveURL("/public/chat");
  await expect(page.getByText("Public session")).toBeVisible();
});

test("privacy notice discloses the model provider path", async ({ page }) => {
  await page.goto("/public/privacy");

  await expect(
    page.getByRole("heading", { level: 1, name: "Privacy and model provider notice" }),
  ).toBeVisible();
  await expect(page.getByText(/may be sent to that model provider/i)).toBeVisible();
  await expect(page.getByText(/Private, authenticated and/i)).toBeVisible();
});

test("public portal pages are responsive and axe-clean", async ({ page }) => {
  for (const width of [375, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    for (const path of ["/public", "/public/privacy"]) {
      await page.goto(path);
      await page.getByRole("main").waitFor();
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      );
      expect(overflow, `${path} at ${width}px`).toBeLessThanOrEqual(1);
      const results = await new AxeBuilder({ page }).analyze();
      expect(results.violations, `${path} at ${width}px`).toEqual([]);
    }
  }
});
