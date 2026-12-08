// @ts-check
const { defineConfig, devices } = require('@playwright/test');

const REPORT_LABEL = process.env.SQE_REPORT_LABEL || 'functional';
const BASE_URL = process.env.DD_BASE_URL || 'http://localhost:8080';

module.exports = defineConfig({
  testDir: '.',
  outputDir: `test-results-${REPORT_LABEL}`,
  testMatch: ['specs/**/*.spec.js', 'usability/**/*.spec.js', 'a11y/**/*.spec.js', 'security/**/*.spec.js'],
  fullyParallel: false,          // tests share one seeded database; keep runs deterministic
  workers: 1,
  retries: 0,                    // a flaky pass must not hide a defect
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [
    ['list'],
    ['html', { outputFolder: `../reports/playwright-${REPORT_LABEL}-html`, open: 'never' }],
    ['junit', { outputFile: `../reports/playwright-${REPORT_LABEL}-junit.xml` }],
    ['json', { outputFile: `../reports/playwright-${REPORT_LABEL}-results.json` }],
  ],
  use: {
    baseURL: BASE_URL,
    trace: 'retain-on-failure',
    screenshot: process.env.SQE_CAPTURE_SCREENSHOTS === '1' ? 'on' : 'only-on-failure',
    video: 'retain-on-failure',
    // Route browser traffic through OWASP ZAP when ZAP_PROXY is set (passive scan, section 4)
    proxy: process.env.ZAP_PROXY ? { server: process.env.ZAP_PROXY } : undefined,
    ignoreHTTPSErrors: !!process.env.ZAP_PROXY,
    // Chromium never proxies localhost unless loopback is removed from the bypass list
    launchOptions: process.env.ZAP_PROXY ? { args: ['--proxy-bypass-list=<-loopback>'] } : {},
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
