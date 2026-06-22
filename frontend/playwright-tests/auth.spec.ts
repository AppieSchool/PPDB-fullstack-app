import { test, expect } from "@playwright/test";
import {testUser} from "./helpers/auth";

test("register page shows an error when passwords do not match", async ({ page }) => {
  await page.goto("/register");

  await page.getByLabel("First name").fill("Jan");
  await page.getByLabel("Last name").fill("Janssen");
  await page.getByLabel("Email").fill(`jan.playwright.${Date.now()}@gmail.com`);
  await page.getByLabel("Date of birth").fill("2002-02-02");
  await page.getByRole("textbox", { name: "Password", exact: true }).fill(testUser.password);
  await page.getByRole("textbox", { name: "Confirm password" }).fill("Different123");
  await page.getByRole("button", { name: /create account/i }).click();

  await expect(page.getByText("Passwords do not match!")).toBeVisible();
});
