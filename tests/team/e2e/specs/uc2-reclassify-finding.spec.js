// UC2 Reclassify a finding (severity / CVSS) and get a new SLA deadline (WF1 -> WF2 hand-over)
// owner: Member 1                       spec: docs/sqe/06_use_cases.md#uc2
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

function addDays(isoDate, days) {
  const d = new Date(`${isoDate}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

async function openEdit(page, id) {
  await page.goto(`/finding/${id}/edit`);
  await expect(page.locator('#id_title')).toBeVisible();
}

async function cvssInput(page) {
  const input = page.locator('#id_cvssv3_score');
  test.skip(await input.count() === 0, 'CVSS fields are disabled in System Settings on this instance');
  return input;
}

test.describe('UC2 Reclassify a finding', () => {
  test.beforeEach(async ({ page }) => { await dd.login(page, 'staff'); });

  test('UC2-MAIN raise severity High -> Critical shortens the SLA to 7 days', async ({ page }) => {
    const f = await dd.createFinding({ severity: 'High' });
    await openEdit(page, f.id);
    await page.selectOption('#id_severity', 'Critical');
    await page.click('input[name="_Finished"]');
    await dd.expectSuccess(page, 'Finding saved successfully.');
    const after = await dd.readFinding(f.id);
    expect(after.severity).toBe('Critical');
    expect(after.numerical_severity).toBe('S0');
    expect(after.sla_expiration_date).toBe(addDays(after.date, dd.SEED.sla.critical));
  });

  test('UC2-ALT1 lower severity to Info removes the SLA deadline', async ({ page }) => {
    const f = await dd.createFinding({ severity: 'Medium' });
    await openEdit(page, f.id);
    await page.selectOption('#id_severity', 'Info');
    await page.click('input[name="_Finished"]');
    await dd.expectSuccess(page, 'Finding saved successfully.');
    const after = await dd.readFinding(f.id);
    expect(after.numerical_severity).toBe('S4');
    expect(after.sla_expiration_date).toBeNull();
  });

  test('UC2-ALT2 CVSS score exactly at the upper limit 10.0 is accepted', async ({ page }) => {
    const f = await dd.createFinding();
    await openEdit(page, f.id);
    const input = await cvssInput(page);
    await input.fill('10.0');
    await page.click('input[name="_Finished"]');
    await dd.expectSuccess(page, 'Finding saved successfully.');
    expect((await dd.readFinding(f.id)).cvssv3_score).toBe(10);
  });

  test('UC2-EXC1 CVSS score 10.1 is blocked and explained', async ({ page }) => {
    const f = await dd.createFinding();
    await openEdit(page, f.id);
    const input = await cvssInput(page);
    await input.fill('10.1');
    await page.click('input[name="_Finished"]');
    const message = await input.evaluate((el) => el.validationMessage);
    expect(message).toMatch(/10/);                         // browser explains the limit
    await expect(page).toHaveURL(new RegExp(`/finding/${f.id}/edit`));
    expect((await dd.readFinding(f.id)).cvssv3_score).toBeNull();
  });

  test('UC2-EXC2 title longer than 511 characters is rejected, not silently cut (BR1)', async ({ page }) => {
    const f = await dd.createFinding();
    await openEdit(page, f.id);
    // the input has maxlength=1000; 600 characters is inside the browser limit but above the 511 rule
    await page.fill('#id_title', 'T'.repeat(600));
    await page.click('input[name="_Finished"]');
    const after = await dd.readFinding(f.id);
    // Specified (test basis BR1, same limit as the API): reject with a message, keep the old title.
    expect(after.title, 'DEF-01: UI accepted and truncated the title').toBe(f.title);
    await expect(page.locator('.help-block, .alert-danger').filter({ hasText: /511|characters/ }).first()).toBeVisible();
  });
});
