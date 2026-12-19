import { expect, test } from "@playwright/test";

test("foundation shell renders", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Lahore Development Authority AI Assistant" }),
  ).toBeVisible();
});
