// Section 3 - full axe-core scan of each use case's key screen.
// Writes one JSON per screen to tests/team/reports/a11y/<label>/axe-<screen>.json
// (A11Y_LABEL=before|after, default "before") and a CSV summary used for the
// de-duplicated Lighthouse+axe issue table (tests/team/a11y/merge_findings.py).
const fs = require('fs');
const path = require('path');
const { test, expect } = require('@playwright/test');
const AxeBuilder = require('@axe-core/playwright').default;
const dd = require('../helpers/dd');

const LABEL = process.env.A11Y_LABEL || 'before';
const OUT = path.join(__dirname, '..', '..', 'reports', 'a11y', LABEL);
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];

async function scan(page, screen) {
  const result = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, `axe-${screen}.json`), JSON.stringify(result, null, 2));
  const rows = result.violations.flatMap((v) => v.nodes.map((n) => [
    screen, v.id, v.impact, JSON.stringify(n.target.join(' ')), JSON.stringify(v.help), v.helpUrl,
  ].join(',')));
  fs.appendFileSync(path.join(OUT, 'axe-summary.csv'), rows.map((r) => `${r}\n`).join(''));
  test.info().annotations.push({ type: 'axe-violations', description: `${screen}: ${result.violations.length}` });
  return result;
}

test.describe(`axe-core scan (${LABEL})`, () => {
  test.beforeAll(() => {
    fs.mkdirSync(OUT, { recursive: true });
    fs.writeFileSync(path.join(OUT, 'axe-summary.csv'), 'screen,rule,impact,target,help,helpUrl\n');
  });

  test('login screen', async ({ page }) => {
    await page.goto('/login');
    await scan(page, 'login');
  });

  test('UC1 add finding screen', async ({ page }) => {
    await dd.login(page);
    await page.goto(`/test/${dd.SEED.products.ra_on.test}/add_findings`);
    await scan(page, 'add-finding');
  });

  test('UC2/UC4 edit finding screen', async ({ page }) => {
    const f = await dd.createFinding();
    await dd.login(page);
    await page.goto(`/finding/${f.id}/edit`);
    await scan(page, 'edit-finding');
  });

  test('UC3 close finding screen (incl. error state)', async ({ page }) => {
    const f = await dd.createFinding();
    await dd.login(page);
    await page.goto(`/finding/${f.id}/close`);
    await scan(page, 'close-finding');
    await page.fill('#id_entry', '  ');
    await page.click('input[type="submit"][value="Close Finding"]');
    await scan(page, 'close-finding-error');
  });

  test('UC5/UC6 view finding screen', async ({ page }) => {
    const f = await dd.createFinding();
    await dd.login(page);
    await page.goto(`/finding/${f.id}`);
    await scan(page, 'view-finding');
  });

  test('fixed screen has no serious or critical violations (after only)', async ({ page }) => {
    test.skip(LABEL !== 'after', 'gate applies to the re-run after the fix');
    const f = await dd.createFinding();
    await dd.login(page);
    await page.goto(`/finding/${f.id}/close`);
    const result = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    const serious = result.violations.filter((v) => ['serious', 'critical'].includes(v.impact));
    expect(serious.map((v) => v.id)).toEqual([]);
  });
});
