import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const mocking = ["1", "true"].includes((process.env.NEXT_PUBLIC_API_MOCKING ?? "").toLowerCase());

test("public chat is hidden when the flag is off", async ({ page }) => {
  test.skip(mocking, "mock-mode config enables public chat");
  await page.goto("/public/chat");
  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
});

test("mock public chat bootstraps a session and streams an answer", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures and the public chat flag");
  await page.goto("/public/chat");
  await expect(page.getByText("Public session")).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign out" })).toHaveCount(0);

  await page.getByLabel("Question").fill("What is public?");
  await page.getByRole("button", { name: "Send question" }).click();

  const answer = page.getByRole("article", { name: "Assistant message" });
  await expect(answer).toContainText("Mock answer to");
  await expect(answer.getByText("Grounded", { exact: true })).toBeVisible();
  await expect(answer.getByText("Confidence: High")).toBeVisible();
  await expect(answer.getByLabel("Source: getting-started.pdf, page 2")).toBeVisible();
});

test("mock public chat suggests corpus questions and sends one", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures and the public chat flag");
  await page.goto("/public/chat");
  await page.getByRole("heading", { name: "Try asking" }).waitFor();

  await page
    .getByRole("button", { name: "What is the maximum building height for a commercial plot?" })
    .click();

  const answer = page.getByRole("article", { name: "Assistant message" });
  await expect(answer).toContainText("Mock answer to");
  await expect(page.getByRole("heading", { name: "Try asking" })).toHaveCount(0);
});

test("mock public chat has no axe violations", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures and the public chat flag");
  await page.goto("/public/chat");
  await page.getByRole("main").waitFor();
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});
