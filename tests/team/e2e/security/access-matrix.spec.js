// Section 4 - automated verification of access decisions through the application.
// Each check records role, action, expected, observed and evidence (screenshot + HTTP
// status) in tests/team/reports/security/access-checks.json.
// Access matrix: docs/sqe/10_security_assessment.md
const fs = require('fs');
const path = require('path');
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

const OUT = path.join(__dirname, '..', '..', 'reports', 'security');
const results = [];

async function csrf(context) {
  const cookies = await context.cookies();
  const c = cookies.find((x) => x.name === 'csrftoken');
  return c ? c.value : '';
}

function record(row, page) {
  const entry = { ...row, at: new Date().toISOString() };
  results.push(entry);
  fs.writeFileSync(path.join(OUT, `${row.id}.json`), JSON.stringify(entry, null, 2));
  return page.screenshot({ path: path.join(OUT, `${row.id}.png`), fullPage: false });
}

test.describe('Access matrix (staff vs product member)', () => {
  test.afterAll(() => {
    fs.mkdirSync(OUT, { recursive: true });
    const rows = fs.readdirSync(OUT).filter(n => /^AC-\d+\.json$/.test(n)).sort().map(n => JSON.parse(fs.readFileSync(path.join(OUT, n), 'utf8')));
    fs.writeFileSync(path.join(OUT, 'access-checks.json'), JSON.stringify(rows, null, 2));
  });
  test.beforeAll(() => fs.mkdirSync(OUT, { recursive: true }));

  test('AC-1 staff may delete a finding (allowed)', async ({ page, context }) => {
    const f = await dd.createFinding();
    await dd.login(page, 'staff');
    await page.goto(`/finding/${f.id}`);
    await expect(page.locator('#delete-finding-form')).toHaveCount(1);       // UI offers the action
    const resp = await page.request.post(`/finding/${f.id}/delete`, {
      form: { id: String(f.id), csrfmiddlewaretoken: await csrf(context) },
      headers: { Referer: `${dd.BASE_URL}/finding/${f.id}` },
      maxRedirects: 0,
    });
    const ctx = await dd.api('staff');
    const gone = (await ctx.get(`/api/v2/findings/${f.id}/`)).status();
    await record({ id: 'AC-1', role: 'staff', action: 'delete finding', expected: 'allowed',
      observed: gone === 404 ? 'allowed' : 'denied', evidence: `POST /finding/${f.id}/delete -> ${resp.status()}; API read-back ${gone}` }, page);
    expect(gone).toBe(404);
  });

  test('AC-2 product member may NOT delete a finding (denied)', async ({ page, context }) => {
    const f = await dd.createFinding();
    await dd.login(page, 'member');
    await page.goto(`/finding/${f.id}`);
    await expect(page.locator('#delete-finding-form')).toHaveCount(0);       // UI hides the action
    const resp = await page.request.post(`/finding/${f.id}/delete`, {
      form: { id: String(f.id), csrfmiddlewaretoken: await csrf(context) },
      headers: { Referer: `${dd.BASE_URL}/finding/${f.id}` },
      maxRedirects: 0,
    });
    const still = await dd.readFinding(f.id);
    await record({ id: 'AC-2', role: 'member', action: 'delete finding', expected: 'denied',
      observed: still ? 'denied' : 'allowed', evidence: `POST /finding/${f.id}/delete -> ${resp.status()}` }, page);
    expect(resp.status()).toBe(403);
  });

  test('AC-3 product member may close a finding of an authorized product (allowed)', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await dd.login(page, 'member');
    await page.goto(`/finding/${f.id}/close`);
    await page.fill('#id_entry', 'access check AC-3');
    await page.click('input[type="submit"][value="Close Finding"]');
    const after = await dd.readFinding(f.id);
    await record({ id: 'AC-3', role: 'member', action: 'close finding (authorized product)', expected: 'allowed',
      observed: after.active ? 'denied' : 'allowed', evidence: `active=${after.active} is_mitigated=${after.is_mitigated}` }, page);
    expect(after.active).toBe(false);
  });

  test('AC-4 product member may NOT view a finding of an unauthorized product (denied)', async ({ page }) => {
    const hidden = dd.SEED.products.hidden.finding;
    await dd.login(page, 'member');
    const resp = await page.goto(`/finding/${hidden}`);
    await record({ id: 'AC-4', role: 'member', action: 'view finding (unauthorized product)', expected: 'denied',
      observed: [403, 404].includes(resp.status()) ? 'denied' : 'allowed', evidence: `GET /finding/${hidden} -> ${resp.status()}` }, page);
    expect([403, 404]).toContain(resp.status());
  });

  test('AC-5 staff may view a finding of any product (allowed)', async ({ page }) => {
    const hidden = dd.SEED.products.hidden.finding;
    await dd.login(page, 'staff');
    const resp = await page.goto(`/finding/${hidden}`);
    await record({ id: 'AC-5', role: 'staff', action: 'view finding (any product)', expected: 'allowed',
      observed: resp.status() === 200 ? 'allowed' : 'denied', evidence: `GET /finding/${hidden} -> ${resp.status()}` }, page);
    expect(resp.status()).toBe(200);
  });

  test('AC-6 product member may NOT add a finding to an unauthorized product (denied)', async ({ page }) => {
    await dd.login(page, 'member');
    const resp = await page.goto(`/test/${dd.SEED.products.hidden.test}/add_findings`);
    await record({ id: 'AC-6', role: 'member', action: 'open add-finding (unauthorized product)', expected: 'denied',
      observed: [403, 404].includes(resp.status()) ? 'denied' : 'allowed', evidence: `GET add_findings -> ${resp.status()}` }, page);
    expect([403, 404]).toContain(resp.status());
  });
});
