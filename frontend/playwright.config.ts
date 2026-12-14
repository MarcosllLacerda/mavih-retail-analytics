import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: 'tests',
  use: {
    baseURL: process.env.MAVIH_TEST_URL ?? 'http://127.0.0.1:3000',
    launchOptions: process.env.MAVIH_CHROMIUM ? { executablePath: process.env.MAVIH_CHROMIUM } : {},
  },
})
