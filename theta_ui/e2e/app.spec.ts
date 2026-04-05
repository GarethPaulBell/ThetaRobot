import { expect, test } from "@playwright/test";

test("login screen loads", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Decision engine for client delivery")).toBeVisible();
});
