import { expect, test } from "@playwright/test";

const mocking = ["1", "true"].includes(process.env.NEXT_PUBLIC_API_MOCKING ?? "");

test("mock banner and contract client are mode-correct", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Lahore Development Authority AI Assistant" }),
  ).toBeVisible();

  const banner = page.getByRole("status", { name: /Mock API/ });
  if (mocking) {
    await expect(banner).toBeVisible();
    // Service-worker mocks intercept browser requests, not Playwright's API context.
    const me = await page.evaluate(async () => {
      const response = await fetch("/api/v1/auth/me");
      return { ok: response.ok, body: (await response.json()) as { email: string } };
    });
    expect(me.ok).toBe(true);
    expect(me.body.email).toBe("admin@example.invalid");
    return;
  }
  await expect(banner).toHaveCount(0);
});
