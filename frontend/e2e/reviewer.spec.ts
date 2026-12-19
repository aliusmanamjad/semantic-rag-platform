import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const mocking = ["1", "true"].includes((process.env.NEXT_PUBLIC_API_MOCKING ?? "").toLowerCase());

async function signInReviewer(page: Page): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email").fill("reviewer@example.invalid");
  await page.getByLabel("Password").fill("fixture-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL("/reviewer");
  await expect(page.getByText("Signed in as reviewer@example.invalid")).toBeVisible();
}

test("reviewer routes require a session via the UX guard", async ({ page }) => {
  await page.goto("/reviewer");
  await expect(page).toHaveURL(/\/login\?next=%2Freviewer/);
});

test("mock reviewer can review documents and duplicates but cannot manage them", async ({
  page,
}) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signInReviewer(page);

  await page.goto("/reviewer");
  await expect(page.getByRole("heading", { name: "Review overview" })).toBeVisible();
  await expect(page.getByText("Duplicate candidates")).toBeVisible();

  await page.goto("/reviewer/documents");
  await expect(page.getByRole("heading", { name: "Documents" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Upload PDF" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Scan inbox" })).toHaveCount(0);

  const row = page.getByRole("row").filter({ hasText: "Getting started" });
  await expect(row).toBeVisible();
  await expect(row.getByRole("button", { name: "Archive" })).toHaveCount(0);
  await expect(row.getByRole("button", { name: "Reprocess" })).toBeVisible();

  await page.goto("/reviewer/duplicates");
  await expect(page.getByRole("heading", { name: "Duplicate review" })).toBeVisible();
  const duplicate = page.getByRole("row").filter({ hasText: "Getting started (copy)" });
  await duplicate.getByRole("button", { name: "Decide" }).click();
  await page.locator("#duplicate-outcome").click();
  await page.getByRole("option", { name: "Reject" }).click();
  await page.getByRole("button", { name: "Save decision" }).click();
  await expect(duplicate).toContainText("REJECTED");

  await page.goto("/reviewer/audit");
  await expect(page.getByRole("heading", { name: "Audit log" })).toBeVisible();

  await page.goto("/admin/users");
  await expect(page).toHaveURL("/dashboard", { timeout: 15_000 });
});

test("reviewer pages have no axe violations", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signInReviewer(page);

  for (const path of [
    "/reviewer",
    "/reviewer/documents",
    "/reviewer/duplicates",
    "/reviewer/audit",
  ]) {
    await page.goto(path);
    await page.getByRole("main").waitFor();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  }
});
