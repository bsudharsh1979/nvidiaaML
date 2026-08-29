import { defineConfig, devices } from "@playwright/test";

// Assumes the web app is running at http://localhost:3000 with the API proxied at /api.
// Start both servers first (see README / docs/DEPLOYMENT.md), then: npx playwright test
export default defineConfig({
  testDir: ".",
  timeout: 30_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: process.env.BASE_URL || "http://localhost:3000",
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
