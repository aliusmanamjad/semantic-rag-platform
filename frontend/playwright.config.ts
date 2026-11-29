import { defineConfig, devices } from "@playwright/test";

const mocking = ["1", "true"].includes((process.env.NEXT_PUBLIC_API_MOCKING ?? "").toLowerCase());

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  // Slow local filesystems make parallel dev-server compilation flaky (2026-11-28).
  workers: process.env.CI ? 2 : 1,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 2 : 0,
  timeout: 60_000,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:3000",
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    // `corepack pnpm` works even where global shims cannot be installed (D-015).
    command: "corepack pnpm dev",
    url: "http://127.0.0.1:3000",
    // Slow local filesystems can exceed two minutes when a new route group is compiled.
    timeout: 240_000,
    reuseExistingServer: !process.env.CI,
    env: {
      NEXT_PUBLIC_API_MOCKING: process.env.NEXT_PUBLIC_API_MOCKING ?? "false",
      NEXT_PUBLIC_PUBLIC_CHAT_ENABLED:
        process.env.NEXT_PUBLIC_PUBLIC_CHAT_ENABLED ?? (mocking ? "true" : "false"),
    },
  },
});
