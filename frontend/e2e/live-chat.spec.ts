import { expect, test, type Page } from "@playwright/test";

const live = process.env.LIVE_CHAT_E2E === "1";
const mocking = ["1", "true"].includes((process.env.NEXT_PUBLIC_API_MOCKING ?? "").toLowerCase());
const publicEnabled = process.env.NEXT_PUBLIC_PUBLIC_CHAT_ENABLED === "true";

function requireLive(requirePublic = false): void {
  test.skip(!live || mocking, "requires LIVE_CHAT_E2E=1 and MSW disabled");
  test.skip(requirePublic && !publicEnabled, "requires the public chat flag");
}

function tokenFrameCount(body: string): number {
  return body.split("\n").reduce((count, line) => {
    if (!line.startsWith("data: ")) return count;
    try {
      const event = JSON.parse(line.slice("data: ".length)) as { type?: unknown };
      return event.type === "token" ? count + 1 : count;
    } catch {
      return count;
    }
  }, 0);
}

async function registerLiveUser(page: Page): Promise<void> {
  const suffix = `${Date.now()}${Math.floor(Math.random() * 10_000)}`;
  const response = await page.request.post("/api/v1/auth/register", {
    data: { email: `live-${suffix}@example.com`, password: "LivePassphrase123!" },
  });
  expect(response.ok(), await response.text()).toBeTruthy();
}

test.describe("live chat", () => {
  test.setTimeout(180_000);

  test("authenticated chat streams, cites, follows up and persists", async ({ page }) => {
    requireLive();
    await registerLiveUser(page);
    await page.goto("/chat");
    await page.getByRole("button", { name: "New chat" }).click();

    await page.getByLabel("Question").fill("What is the retention policy?");
    const [firstStream] = await Promise.all([
      page.waitForResponse(
        (response) => response.url().includes("/api/v1/rag/chat") && response.status() === 200,
      ),
      page.getByRole("button", { name: "Send question" }).click(),
    ]);

    const answer = page.getByRole("article", { name: "Assistant message" }).first();
    await expect(answer).toContainText("retention policy is immutable");
    await expect(answer.getByText("Grounded", { exact: true })).toBeVisible();
    await expect(answer.getByLabel("Source: live-chat-fixture.pdf, page 1")).toBeVisible();
    expect(tokenFrameCount(await firstStream.text())).toBeGreaterThan(1);

    await page.getByLabel("Question").fill("Are originals overwritten?");
    await page.getByRole("button", { name: "Send question" }).click();
    await expect(page.getByRole("article", { name: "Assistant message" })).toHaveCount(2);

    await page.reload();
    const conversation = page
      .getByRole("navigation", { name: "Conversations" })
      .getByRole("button", { name: /4 messages/ });
    await expect(conversation).toBeVisible();
    await conversation.click();
    await expect(page.getByRole("article", { name: "Assistant message" })).toHaveCount(2);
  });

  test("authenticated chat surfaces a real stream error", async ({ page }) => {
    requireLive();
    await registerLiveUser(page);
    await page.goto("/chat");
    await page.getByLabel("Question").fill("What is the retention policy? /error");
    await page.getByRole("button", { name: "Send question" }).click();

    await expect(page.getByRole("alert").filter({ hasText: "unavailable" })).toBeVisible();
    await expect(page.getByText("Incomplete answer")).toBeVisible();
  });

  test("public chat streams a citation and isolates sessions", async ({ browser }) => {
    requireLive(true);
    const context = await browser.newContext();
    const page = await context.newPage();
    await page.goto("/public/chat");
    await expect(page.getByText("Public session")).toBeVisible();

    await page.getByLabel("Question").fill("What is the retention policy?");
    await page.getByRole("button", { name: "Send question" }).click();
    const answer = page.getByRole("article", { name: "Assistant message" });
    await expect(answer).toContainText("retention policy is immutable");
    await expect(answer.getByLabel("Source: live-chat-fixture.pdf, page 1")).toBeVisible();

    const otherContext = await browser.newContext();
    const otherPage = await otherContext.newPage();
    await otherPage.goto("/public/chat");
    await expect(
      otherPage.getByText("Ask a question to search public knowledge bases."),
    ).toBeVisible();
    await expect(otherPage.getByRole("article", { name: "Assistant message" })).toHaveCount(0);

    await otherContext.close();
    await context.close();
  });
});
