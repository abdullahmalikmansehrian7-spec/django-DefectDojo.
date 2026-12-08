// UC6 Accept the risk of a finding (simple risk acceptance, WF2 / BR3)   owner: Member 3
// spec: docs/sqe/06_use_cases.md#uc6
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

test.describe('UC6 Accept risk', () => {
  test.beforeEach(async ({ page }) => { await dd.login(page, 'staff'); });

  test('UC6-MAIN accept risk from the finding menu (product allows simple acceptance)', async ({ page }) => {
    const f = await dd.createFinding({ active: true }, 'ra_on');
    await page.goto(`/finding/${f.id}`);
    await dd.openFindingMenu(page);
    await page.getByRole('link', { name: /^\s*Accept Risk\s*$/ }).click();
    await expect(page.locator('.alert')).toContainText('Finding risk accepted.');
    const after = await dd.readFinding(f.id);
    expect(after.risk_accepted).toBe(true);
    expect(after.active).toBe(false);                       // BR4: accepted => inactive
  });

  test('UC6-ALT1 unaccept the risk re-activates the finding', async ({ page }) => {
    const f = await dd.createFinding({ active: false, risk_accepted: true }, 'ra_on');
    await page.goto(`/finding/${f.id}`);
    await dd.openFindingMenu(page);
    await page.getByRole('link', { name: /Unaccept Risk/ }).click();
    await expect(page.locator('.alert')).toContainText('Finding risk unaccepted.');
    const after = await dd.readFinding(f.id);
    expect(after.risk_accepted).toBe(false);
    expect(after.active).toBe(true);
  });

  test('UC6-ALT2 accept risk through Edit Finding (checkbox)', async ({ page }) => {
    const f = await dd.createFinding({ active: true }, 'ra_on');
    await page.goto(`/finding/${f.id}/edit`);
    await page.setChecked('#id_active', false);
    await page.setChecked('#id_risk_accepted', true);
    await page.click('input[name="_Finished"]');
    await dd.expectSuccess(page, 'Finding saved successfully.');
    expect((await dd.readFinding(f.id)).risk_accepted).toBe(true);
  });

  test('UC6-EXC1 product without simple risk acceptance offers no option and refuses the action', async ({ page }) => {
    const f = await dd.createFinding({ active: true }, 'ra_off');
    await page.goto(`/finding/${f.id}`);
    await dd.openFindingMenu(page);
    await expect(page.getByRole('link', { name: /^\s*Accept Risk\s*$/ })).toHaveCount(0);
    await page.goto(`/finding/${f.id}/edit`);
    await expect(page.locator('#id_risk_accepted')).toHaveCount(0);
    expect((await dd.readFinding(f.id)).risk_accepted).toBe(false);
  });

  test('UC6-EXC2 an active finding cannot be risk accepted in the edit form (BR2/BR4)', async ({ page }) => {
    const f = await dd.createFinding({ active: true }, 'ra_on');
    await page.goto(`/finding/${f.id}/edit`);
    await page.setChecked('#id_active', true);
    await page.setChecked('#id_risk_accepted', true);
    await page.click('input[name="_Finished"]');
    await expect(page.locator('.alert-danger').filter({ hasText: 'Active findings cannot be risk accepted.' }).first()).toBeVisible();
    const after = await dd.readFinding(f.id);
    expect(after.risk_accepted).toBe(false);
    expect(after.active).toBe(true);
  });
});
