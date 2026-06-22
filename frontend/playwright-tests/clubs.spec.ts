import { test, expect } from "@playwright/test";
import { loginWithTestUser } from "./helpers/auth";

test("user can open clubs page", async ({ page }) => {
  await loginWithTestUser(page);

  await page.getByRole("button", { name: /☰/ }).click();
  await page.getByRole("button", { name: /clubs/i }).click();

  await expect(page).toHaveURL(/\/clubs$/);
});

test("user can request a new club", async ({ page }) => {
  const clubName = `Playwright Club ${Date.now()}`;

  await loginWithTestUser(page);

  await page.getByRole("button", { name: /☰/ }).click();
  await page.getByRole("button", { name: /clubs/i }).click();

  await page.getByRole("button", { name: /request new club/i }).click();
  await page.getByPlaceholder("e.g. TC The Smash").fill(clubName);
  await page.getByPlaceholder("e.g. Antwerp").fill("Antwerp");
  await page.getByRole("button", { name: /submit request/i }).click();

  await expect(
    page.getByText(/request submitted|pending club request/i),
  ).toBeVisible();
});

test("user can request to join an existing club", async ({ page }) => {
  await loginWithTestUser(page);

  await page.getByRole("button", { name: /☰/ }).click();
  await page.getByRole("button", { name: /clubs/i }).click();

  const clubCard = page.locator(".club-card-item").filter({
    hasText: "Demo Club",
  });

  await expect(clubCard).toBeVisible();

  const requestButton = clubCard.getByRole("button", { name: /request/i });

  if (await requestButton.isVisible()) {
    await requestButton.click();
    await page
      .getByPlaceholder(/why do you want to join/i)
      .fill("I want to participate in competitions.");
    await page.getByRole("button", { name: /send request/i }).click();
  }

  await expect(
    page.getByText(/request sent|request submitted|pending request|request pending/i).first(),
  ).toBeVisible();
});
