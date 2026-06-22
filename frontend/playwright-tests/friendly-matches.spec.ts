import { test, expect } from "@playwright/test";
import {
  createAccountIfNeeded,
  loginWithAccount,
  loginWithTestUser,
  logout,
  opponentUser,
} from "./helpers/auth";
import { tomorrowAtNoon } from "./helpers/date";

test("opponent can accept a friendly match and see it on the calendar", async ({ page }) => {
  const matchDate = tomorrowAtNoon();

  await createAccountIfNeeded(page, opponentUser);
  await loginWithTestUser(page);

  await page.getByRole("button", { name: "☰" }).click();
  await page.getByRole("button", { name: /friendly/i }).click();

  await page.getByRole("button", { name: /padel/i }).click();
  await page.getByLabel("Add opponent").selectOption({ label: "Playwright Opponent" });
  await page.getByRole("button", { name: "+" }).last().click();
  await page.getByRole("button", { name: "Next" }).click();

  await page.locator('input[type="datetime-local"]').fill(matchDate.inputValue);
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByRole("button", { name: /create & invite/i }).click();

  await expect(page.getByText(/friendly match created/i)).toBeVisible();

  await logout(page);
  await loginWithAccount(page, opponentUser);

  await page.getByRole("button", { name: "☰" }).click();
  await page.getByRole("button", { name: /friendly/i }).click();
  await page.getByRole("tab", { name: /my matches/i }).click();
  await page.getByRole("button", { name: /accept/i }).first().click();

  await expect(page.getByText(/invite accepted/i)).toBeVisible();

  await page.getByRole("button", { name: "☰" }).click();
  await page.getByRole("button", { name: /availability/i }).click();
  await page.getByRole("button", { name: matchDate.day, exact: true }).click();

  const dayPanel = page.locator(".calendar-day-panel");
  await expect(dayPanel.getByText(/friendly match/i).first()).toBeVisible();
  await expect(dayPanel.getByText(/12:00 - 13:30/i).first()).toBeVisible();
});
