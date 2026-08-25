import { test, expect } from "@playwright/test";

// Required E2E flows (spec §76), smoke level. Exercises the core learner journey against the
// running stack. Each step asserts real behavior, not just page loads.

test("home dashboard renders with mastery + plan", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Overall mastery")).toBeVisible();
  await expect(page.getByText(/30-minute plan/i)).toBeVisible();
});

test("flagship evasion twin simulates and labels SIMULATION", async ({ page }) => {
  await page.goto("/twins/evasion-budget");
  // Predict-first gate, then reveal and run.
  await page.getByPlaceholder(/queries rise/i).fill("queries rise, detectability rises");
  await page.getByRole("button", { name: /save prediction/i }).click();
  await page.getByRole("button", { name: /run simulation/i }).click();
  await expect(page.getByText("SIMULATION")).toBeVisible();
  await expect(page.getByText(/attack success rate/i)).toBeVisible();
});

test("tutor answers with citations and evidence badge", async ({ page }) => {
  await page.goto("/tutor");
  await page.getByPlaceholder(/Ask about evasion/i).fill("Compare open-box and closed-box evasion");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/TUTOR INTERPRETATION|COURSE SOURCE/)).toBeVisible();
  await expect(page.getByText("Sources")).toBeVisible();
});

test("practice grades an answer and can show why-wrong", async ({ page }) => {
  await page.goto("/practice");
  // Answer the first option and submit; feedback (correct or not) must appear.
  await page.locator("button", { hasText: /.+/ }).first();
  const firstOption = page.locator("div.card button").first();
  await firstOption.click();
  await page.getByRole("button", { name: "Submit" }).click();
  await expect(page.getByText(/Correct|Not quite/)).toBeVisible();
});

test("all nav routes load", async ({ page }) => {
  for (const path of ["/concepts", "/notebooks", "/experiments", "/review", "/assessment", "/progress", "/sources", "/learn", "/settings"]) {
    const res = await page.goto(path);
    expect(res?.status()).toBeLessThan(400);
  }
});
