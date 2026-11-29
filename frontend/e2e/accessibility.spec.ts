import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

for (const path of ["/", "/design-system"]) {
  test(`core shell has no axe violations: ${path}`, async ({ page }) => {
    await page.goto(path);
    // In mock mode the provider waits for the MSW worker before rendering children.
    await page.getByRole("main").waitFor();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  });
}
