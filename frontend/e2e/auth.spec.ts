import { expect, test } from "@playwright/test";

const mocking = ["1", "true"].includes(process.env.NEXT_PUBLIC_API_MOCKING ?? "");

test("registration validates before submitting", async ({ page }) => {
  await page.goto("/register");
  await page.getByLabel("Email").fill("bad");
  await page.getByLabel("Password").fill("short");
  await page.getByRole("button", { name: "Create account" }).click();

  await expect(page.getByText("Enter a valid email address")).toBeVisible();
  await expect(page.getByText("Use at least 12 characters")).toBeVisible();
});

test("UX guard redirects anonymous users to sign in", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login\?next=%2Fdashboard/);
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("login and logout update the session", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await page.goto("/login");
  await page.getByLabel("Email").fill("admin@example.invalid");
  await page.getByLabel("Password").fill("fixture-password");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL("/");
  await expect(page.getByText("Signed in as admin@example.invalid")).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL("/login");
});

test("anonymous home exposes sign-in and sign-up actions", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await page.addInitScript(() => {
    document.cookie = "mock_signed_out=1; path=/; SameSite=Lax";
  });

  await page.goto("/");
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Create account" })).toBeVisible();

  await page.getByRole("link", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/register/, { timeout: 15_000 });
  await expect(page.getByRole("heading", { name: "Create account" })).toBeVisible();
});

test("admin console shortcut opens the admin landing page", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await page.goto("/login");
  await page.getByLabel("Email").fill("admin@example.invalid");
  await page.getByLabel("Password").fill("fixture-password");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("link", { name: "Admin console" })).toBeVisible();
  await page.getByRole("link", { name: "Admin console" }).click();

  await expect(page).toHaveURL(/\/admin$/);
  await expect(page.getByRole("heading", { name: "Admin overview" })).toBeVisible();
});

test("rotates an expired access token and retries the session query", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  let expiredOnce = false;
  await page.route("**/api/v1/auth/me", async (route) => {
    if (!expiredOnce) {
      expiredOnce = true;
      await route.fulfill({
        status: 401,
        contentType: "application/json",
        body: JSON.stringify({
          error: { code: "UNAUTHORIZED", message: "Expired", request_id: "e2e-expired" },
        }),
      });
      return;
    }
    await route.continue();
  });

  await page.goto("/login");
  await page.getByLabel("Email").fill("admin@example.invalid");
  await page.getByLabel("Password").fill("fixture-password");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL("/");
  await expect(page.getByText("Signed in as admin@example.invalid")).toBeVisible();
});

test("registration creates a session with mock fixtures", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await page.goto("/register");
  await page.getByLabel("Email").fill("new@example.invalid");
  await page.getByLabel("Password").fill("a-long-fixture-password");
  await page.getByRole("button", { name: "Create account" }).click();

  await expect(page).toHaveURL("/");
  await expect(page.getByText("Signed in as admin@example.invalid")).toBeVisible();
});
