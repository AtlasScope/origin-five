import { defineConfig, devices } from '@playwright/test'

/**
 * Browser checks against the production build. Phones here are emulated in Chromium: screen size,
 * touch and pixel ratio. That is not the same as holding one, and PROGRESS.md says so.
 */
const phone = { ...devices['iPhone 15'], defaultBrowserType: undefined, browserName: 'chromium' as const }
export default defineConfig({
  testDir: 'e2e',
  timeout: 60_000,
  expect: { timeout: 12_000 },
  fullyParallel: true,
  workers: process.env.CI ? 2 : undefined,
  reporter: [['list']],
  use: {
    baseURL: process.env.BASE_URL ?? 'http://127.0.0.1:4173',
    launchOptions: { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] },
  },
  webServer: process.env.BASE_URL ? undefined : { command: 'npx vite preview --host 127.0.0.1 --port 4173 --strictPort', url: 'http://127.0.0.1:4173', reuseExistingServer: true },
  projects: [
    { name: 'phone', use: phone },
    { name: 'landscape', use: { ...phone, viewport: { width: 852, height: 393 }, screen: { width: 852, height: 393 } } },
    { name: 'desktop', use: { browserName: 'chromium', viewport: { width: 1440, height: 900 } } },
  ],
})
