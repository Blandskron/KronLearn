import { defineConfig, devices } from '@playwright/test';

// Por defecto levanta `ng serve`. Con KRONLEARN_E2E_URL apunta a un frontend ya desplegado (por ejemplo,
// el stack Docker en http://localhost:8080) y no arranca ningún servidor.
const externalUrl = process.env['KRONLEARN_E2E_URL'];
const baseURL = externalUrl || 'http://localhost:4200';

export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  fullyParallel: true,
  forbidOnly: !!process.env['CI'],
  retries: process.env['CI'] ? 1 : 0,
  reporter: process.env['CI'] ? [['github'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL,
    trace: 'on-first-retry',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: externalUrl
    ? undefined
    : {
        command: 'npm run start',
        url: baseURL,
        reuseExistingServer: !process.env['CI'],
        timeout: 180_000,
      },
});
