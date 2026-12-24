import { defineConfig, devices } from '@playwright/test'

// Needs the app running with an EMPTY database: the test creates its own family.
// E2E_URL=http://IP:8090 npm run e2e
export default defineConfig({
  testDir: 'e2e',
  timeout: 45_000,
  use: {
    ...devices['iPhone 13'],
    browserName: 'chromium',
    baseURL: process.env.E2E_URL ?? 'http://localhost:5173',
    actionTimeout: 5_000,
  },
})
