// Lighthouse CI configuration: accessibility, best practices and SEO for the key screen of
// each use case, logged in as the staff test account (puppeteer login script).
// Run:  node tests/team/a11y/prepare-targets.cjs  &&  LH_LABEL=before npx lhci collect --config=tests/team/a11y/lighthouserc.cjs
//       then: npx lhci upload --config=tests/team/a11y/lighthouserc.cjs
const fs = require('fs');
const path = require('path');

const BASE = process.env.DD_BASE_URL || 'http://localhost:8080';
const LABEL = process.env.LH_LABEL || 'before';
const targets = JSON.parse(fs.readFileSync(path.join(__dirname, 'targets.json'), 'utf8'));

module.exports = {
  ci: {
    collect: {
      url: [
        `${BASE}/test/${targets.test}/add_findings`,      // UC1
        `${BASE}/finding/${targets.finding}/edit`,        // UC2, UC4-ALT1
        `${BASE}/finding/${targets.finding}/close`,       // UC3, UC4
        `${BASE}/finding/${targets.finding}`,             // UC5, UC6
      ],
      numberOfRuns: 1,
      puppeteerScript: path.relative(process.cwd(), path.join(__dirname, 'lh-login.cjs')),
      puppeteerLaunchOptions: { args: ['--no-sandbox'] },
      chromePath: process.env.CHROME_PATH,
      settings: {
        onlyCategories: ['accessibility', 'best-practices', 'seo'],
        disableStorageReset: true,          // keep the session cookie set by the login script
        preset: 'desktop',
      },
    },
    upload: {
      target: 'filesystem',
      outputDir: path.relative(process.cwd(), path.join(__dirname, '..', 'reports', 'lighthouse', LABEL)),
      reportFilenamePattern: '%%PATHNAME%%-%%DATETIME%%-report.%%EXTENSION%%',
    },
  },
};
