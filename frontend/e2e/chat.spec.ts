import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const mocking = ["1", "true"].includes((process.env.NEXT_PUBLIC_API_MOCKING ?? "").toLowerCase());

async function signIn(page: Page): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email").fill("admin@example.invalid");
  await page.getByLabel("Password").fill("fixture-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL("/admin");
}

test("chat requires a session via the UX guard", async ({ page }) => {
  await page.goto("/chat");
  await expect(page).toHaveURL(/\/login\?next=%2Fchat/);
});

test("mock chat streams an answer with citations and a derived title", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/chat");
  await page.getByRole("button", { name: "New chat" }).click();
  await page.getByLabel("Question").fill("How do I get started?");
  await page.getByRole("button", { name: "Send question" }).click();

  const userMessage = page.getByRole("article", { name: "User message" });
  await expect(userMessage).toContainText("How do I get started?");
  const answer = page.getByRole("article", { name: "Assistant message" });
  await expect(answer).toContainText("Mock answer to");
  await expect(answer.getByText("Grounded", { exact: true })).toBeVisible();
  await expect(answer.getByText("Confidence: High")).toBeVisible();
  await expect(answer.getByLabel("Source: getting-started.pdf, page 2")).toBeVisible();
  await expect(
    page.getByRole("navigation", { name: "Conversations" }).getByText("How do I get started?"),
  ).toBeVisible();
});

test("mock chat shows stream errors", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/chat");
  await page.getByLabel("Question").fill("/error");
  await page.getByRole("button", { name: "Send question" }).click();

  await expect(page.getByRole("alert").filter({ hasText: "unavailable" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Stop answer" })).toHaveCount(0);
});

test("mock chat can stop a partial answer", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/chat");
  await page.getByLabel("Question").fill("/abort");
  await page.getByRole("button", { name: "Send question" }).click();
  await expect(page.getByRole("button", { name: "Stop answer" })).toBeVisible();
  await page.getByRole("button", { name: "Stop answer" }).click();

  await expect(page.getByText("Incomplete answer")).toBeVisible();
});

test("chat fits a mobile viewport", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await page.setViewportSize({ width: 375, height: 812 });
  await signIn(page);
  await page.goto("/chat");
  await expect(page.getByLabel("Question")).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
});

test("chat has no axe violations", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/chat");
  await page.getByRole("main").waitFor();
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});
