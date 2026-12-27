import { defineConfig, devices } from '@playwright/test'

const inCi = Boolean(process.env.CI)
const baseURL = 'http://localhost:4173'

// The tests run against the built app in dist/, "npm test" builds it first.
export default defineConfig({
  testDir: './e2e',
  forbidOnly: inCi,
  retries: 0, // a test that only passes sometimes should be noticed
  reporter: inCi ? [['github'], ['html', { open: 'never' }]] : 'list',
  // The service worker would answer before the fake API. It has its own tests in pwa.spec.ts.
  use: { baseURL, locale: 'de-DE', trace: 'retain-on-failure', serviceWorkers: 'block' },
  projects: [
    // The smallest width we support, see the rules for the frontend.
    { name: 'phone', use: { ...devices['Pixel 7'], viewport: { width: 360, height: 740 } } },
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: {
    command: 'npm run preview -- --port 4173 --strictPort',
    url: baseURL,
    // Another server on this port could show an old state of the app.
    reuseExistingServer: false,
  },
})
