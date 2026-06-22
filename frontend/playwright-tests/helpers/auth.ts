import { expect, type Page } from "@playwright/test";

export const testUser = {
  firstName: "Playwright",
  lastName: "User",
  email: "playwright.user@gmail.com",
  password: "Something123",
  dateOfBirth: "2000-01-01",
};

export const opponentUser = {
  firstName: "Playwright",
  lastName: "Opponent",
  email: "playwright.opponent@gmail.com",
  password: "Something123",
  dateOfBirth: "2000-01-01",
};

type TestAccount = typeof testUser;

export async function createAccountIfNeeded(page: Page, account: TestAccount = testUser) {
  await page.goto("/register");

  await page.getByLabel("First name").fill(account.firstName);
  await page.getByLabel("Last name").fill(account.lastName);
  await page.getByLabel("Email").fill(account.email);
  await page.getByLabel("Date of birth").fill(account.dateOfBirth);
  await page.getByRole("textbox", { name: "Password", exact: true }).fill(account.password);
  await page.getByRole("textbox", { name: "Confirm password" }).fill(account.password);
  await page.getByRole("button", { name: /create account/i }).click();

  await page.waitForLoadState("networkidle");

  // Verify the account via the test-only backdoor to keep tests working
  await page.request.post("/api/auth/verify-test-user", {
    data: { email: account.email }
  });
}

export async function loginWithTestUser(page: Page) {
  await loginWithAccount(page, testUser);
}

export async function loginWithAccount(page: Page, account: TestAccount) {
  await createAccountIfNeeded(page, account);

  if (!page.url().includes("/login")) {
    await page.goto("/login");
  }

  await page.getByLabel("Email").fill(account.email);
  await page.getByRole("textbox", { name: "Password", exact: true }).fill(account.password);
  await page.getByRole("button", { name: /^log in$/i }).click();

  await expect(page).toHaveURL("/");
  await expect(page.getByRole("button", { name: /logout/i })).toBeVisible();
}

export async function logout(page: Page) {
  await page.getByRole("button", { name: /logout/i }).click();
  await expect(page.getByRole("button", { name: /login/i })).toBeVisible();
}
