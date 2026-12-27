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

test("admin routes require a session via the UX guard", async ({ page }) => {
  await page.goto("/admin");
  await expect(page).toHaveURL(/\/login\?next=%2Fadmin/);
});

test("mock admin dashboard shows API-reported stats", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin");
  await expect(page.getByRole("heading", { name: "Admin overview" })).toBeVisible();
  await expect(page.getByText("Duplicate candidates")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Recent activity" })).toBeVisible();
});

test("mock chunk configuration page is informational only", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/embedding-chunk-config");
  await expect(page.getByRole("heading", { name: "Chunking policy" })).toBeVisible();
  await expect(page.getByText("Recursive character splitting (page-aware)")).toBeVisible();
  await expect(page.getByRole("button", { name: /save configuration/i })).toHaveCount(0);
  await expect(page.getByRole("spinbutton")).toHaveCount(0);
});

test("mock knowledge base CRUD updates the table", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/knowledge-bases");

  await page.getByRole("button", { name: "New knowledge base" }).click();
  await page.getByLabel("Name").fill("E2E guides");
  await page.getByLabel("Description").fill("Created in the browser test");
  await page.getByRole("button", { name: "Save" }).click();

  const row = page.getByRole("row").filter({ hasText: "E2E guides" });
  await expect(row).toBeVisible();
  await row.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("button", { name: "Delete", exact: true }).last().click();
  await expect(page.getByRole("row").filter({ hasText: "E2E guides" })).toHaveCount(0);
});

test("mock clicking a knowledge base opens its documents", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/knowledge-bases");

  const row = page.getByRole("row").filter({ hasText: "Product manuals" });
  await row.getByRole("link", { name: "Product manuals" }).click();

  await expect(page).toHaveURL(/\/admin\/documents\?kb_id=00000000-0000-4000-8000-000000000010$/);
  await expect(page.getByRole("row").filter({ hasText: "Getting started" })).toBeVisible();
  await expect(page.getByRole("row").filter({ hasText: "Scanned appendix" })).toHaveCount(0);
});

test("mock upload stays in a non-terminal state", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/documents");
  await page.getByRole("button", { name: "Upload PDF" }).first().click();
  await page.locator("#upload-file").setInputFiles({
    name: "e2e-manual.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("%PDF-1.4 e2e fixture"),
  });
  await page.getByRole("button", { name: "Upload", exact: true }).click();

  await expect(page.getByRole("status").filter({ hasText: "Upload accepted" })).toContainText(
    "Processing is not confirmed yet",
  );
  const row = page.getByRole("row").filter({ hasText: "e2e-manual.pdf" });
  await expect(row).toContainText("Validating");
  await expect(row.getByText("Indexed", { exact: true })).toHaveCount(0);
});

test("mock archive removes a document and restore brings it back", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/documents");

  const row = page.getByRole("row").filter({ hasText: "Getting started" });
  await expect(row).toBeVisible();
  await row.getByRole("button", { name: "Archive" }).click();
  await expect(page.getByRole("row").filter({ hasText: "Getting started" })).toHaveCount(0);

  await page.locator("#document-archive-filter").click();
  await page.getByRole("option", { name: "Include archived" }).click();
  const archivedRow = page.getByRole("row").filter({ hasText: "Getting started" });
  await expect(archivedRow).toContainText("Archived");
  await expect(archivedRow.getByRole("button", { name: "Reprocess" })).toHaveCount(0);
  await archivedRow.getByRole("button", { name: "Restore" }).click();
  await expect(archivedRow).not.toContainText("Archived");

  await page.locator("#document-archive-filter").click();
  await page.getByRole("option", { name: "Active documents" }).click();
  await expect(page.getByRole("row").filter({ hasText: "Getting started" })).toBeVisible();

  await page.getByRole("link", { name: "Admin console" }).click();
  await expect(page.getByRole("heading", { name: "Recent activity" })).toBeVisible();
  await expect(page.getByText("DOCUMENT_ARCHIVED").first()).toBeVisible();
});

test("mock document detail shows versions, jobs, and extraction results", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/documents");
  await page
    .getByRole("row")
    .filter({ hasText: "Getting started" })
    .getByRole("link", { name: "View" })
    .click();

  // The dynamic document route is compiled on first navigation on slow filesystems.
  await expect(page.getByRole("heading", { name: "Versions" })).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole("heading", { name: "Processing jobs" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Page extraction" })).toBeVisible();
  await expect(page.getByRole("row").filter({ hasText: "INDEXING" })).toContainText("SUCCEEDED");
});

test("mock duplicate decision and history reflect current status", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/duplicates");
  const row = page.getByRole("row").filter({ hasText: "Getting started (copy)" });
  await expect(row).toContainText("PENDING");
  await row.getByRole("button", { name: "Decide" }).click();

  await page.locator("#duplicate-outcome").click();
  await page.getByRole("option", { name: "Reject" }).click();
  await page.getByRole("button", { name: "Save decision" }).click();
  await expect(row).toContainText("REJECTED");

  await row.getByRole("button", { name: "History" }).click();
  await expect(page.getByRole("dialog")).toContainText("Current status");
  await expect(page.getByRole("dialog")).toContainText("DUPLICATE_DECISION");
  await expect(page.getByRole("dialog")).toContainText(
    "does not expose per-decision notes or outcomes",
  );
});

test("admin document library has no axe violations", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/documents");
  await page.getByRole("main").waitFor();
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});

test("mock admin changes another user's role but cannot edit self", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/users");

  const selfRow = page.getByRole("row").filter({ hasText: "admin@example.invalid" });
  await expect(selfRow.getByRole("button", { name: "Edit access" })).toBeDisabled();

  const row = page.getByRole("row").filter({ hasText: "analyst@example.invalid" });
  await expect(row.getByText("User", { exact: true })).toBeVisible();
  await row.getByRole("button", { name: "Edit access" }).click();

  await expect(page.getByRole("dialog")).toContainText("Edit user access");
  await page.getByLabel("Role").click();
  await page.getByRole("option", { name: "Admin" }).click();
  await page.getByRole("button", { name: "Save" }).click();

  await expect(page.getByText("User access updated.")).toBeVisible();
  await expect(row.getByText("Admin", { exact: true })).toBeVisible();
});

test("mock admin creates and revokes an API key", async ({ page }) => {
  test.skip(!mocking, "requires mock API fixtures");
  await signIn(page);
  await page.goto("/admin/api-keys");

  await page.getByRole("button", { name: "Create API key" }).click();
  await page.getByLabel("Name").fill("E2E reporting key");
  await page.getByRole("checkbox", { name: "Product manuals" }).check();
  await page.getByRole("button", { name: "Create key" }).click();

  await expect(page.getByRole("heading", { name: "API key created" })).toBeVisible();
  await expect(page.getByText("mock-key-never-real")).toBeVisible();

  // The list refetches from the mock API, proving mutation invalidation works.
  const row = page.getByRole("row").filter({ hasText: "E2E reporting key" });
  await expect(row).toBeVisible();
  await row.getByRole("button", { name: "Revoke" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Revoke" }).click();
  await expect(row.getByText("Revoked", { exact: true })).toBeVisible();
});

for (const path of ["/admin/users", "/admin/audit", "/admin/api-keys", "/api-info"]) {
  test(`admin management page has no axe violations: ${path}`, async ({ page }) => {
    test.skip(!mocking, "requires mock API fixtures");
    await signIn(page);
    await page.goto(path);
    await page.getByRole("main").waitFor();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  });
}
