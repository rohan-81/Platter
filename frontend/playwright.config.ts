import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 300000,
  expect: { timeout: 20000 },
  use: {
    baseURL: process.env.TEST_ORIGIN || "http://127.0.0.1:3000",
    launchOptions: { executablePath: process.env.CHROMIUM || undefined },
  },
});
