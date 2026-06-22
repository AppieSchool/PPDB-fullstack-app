import { test, expect } from "@playwright/test";
import { loginWithTestUser } from "./helpers/auth";

test("non-admin user cannot access admin pages", async ({ page }) => {
  await loginWithTestUser(page);

  await page.getByRole("button", { name: "☰" }).click();
  await expect(page.getByRole("button", { name: /^admin$/i })).toHaveCount(0);

  await page.goto("/admin");
  await expect(page).toHaveURL("/");

  await page.goto("/admin/club-requests");
  await expect(page).toHaveURL("/");
});
