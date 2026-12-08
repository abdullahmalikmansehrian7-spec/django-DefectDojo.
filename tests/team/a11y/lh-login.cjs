// Puppeteer script run by Lighthouse CI before auditing: logs in as the staff test user
// so the audited screens are the real logged-in task screens.
const fs = require('fs');
const path = require('path');

const seed = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'setup', '.seed.json'), 'utf8'));
const BASE = process.env.DD_BASE_URL || 'http://localhost:8080';

module.exports = async (browser) => {
  const page = await browser.newPage();
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle0' });
  await page.type('#id_username', seed.users.staff.username);
  await page.type('#id_password', seed.password);
  await Promise.all([page.waitForNavigation({ waitUntil: 'networkidle0' }), page.click('button[type="submit"]')]);
  if (page.url().includes('/login')) throw new Error('Lighthouse login failed');
  await page.close();
};
