// UC4 Classify a finding as false positive / out of scope (WF2)   owner: Member 2
// spec: docs/sqe/06_use_cases.md#uc4
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

test.describe('UC4 Classify as false positive', () => {
  test.beforeEach(async ({ page }) => { await dd.login(page, 'staff'); });

  test('UC4-MAIN close as false positive', async ({ page }) => {
    const f = await dd.createFinding({ active: true, verified: false });
    await page.goto(`/finding/${f.id}/close`);
    await page.fill('#id_entry', 'Scanner flagged a sanitised parameter (synthetic).');
    await page.setChecked('#id_false_p', true);
    await page.click('input[type="submit"][value="Close Finding"]');
    await dd.expectSuccess(page, 'Finding closed.');
    const after = await dd.readFinding(f.id);
    expect(after.false_p).toBe(true);
    expect(after.active).toBe(false);
    expect(after.verified).toBe(false);
  });

  test('UC4-ALT1 mark false positive through Edit Finding', async ({ page }) => {
    const f = await dd.createFinding({ active: true, verified: false });
    await page.goto(`/finding/${f.id}/edit`);
    await page.setChecked('#id_active', false);
    await page.setChecked('#id_verified', false);
    await page.setChecked('#id_false_p', true);
    await page.click('input[name="_Finished"]');
    await dd.expectSuccess(page, 'Finding saved successfully.');
    const after = await dd.readFinding(f.id);
    expect(after.false_p).toBe(true);
    expect(after.active).toBe(false);
  });

  test('UC4-ALT2 close as out of scope', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await page.goto(`/finding/${f.id}/close`);
    await page.fill('#id_entry', 'Third-party component outside this engagement');
    await page.setChecked('#id_out_of_scope', true);
    await page.click('input[type="submit"][value="Close Finding"]');
    await dd.expectSuccess(page, 'Finding closed.');
    const after = await dd.readFinding(f.id);
    expect(after.out_of_scope).toBe(true);
    expect(after.active).toBe(false);
  });

  test('UC4-EXC1 a verified finding cannot also be a false positive (BR2)', async ({ page }) => {
    const f = await dd.createFinding({ active: true, verified: true });
    await page.goto(`/finding/${f.id}/edit`);
    await page.setChecked('#id_active', false);
    await page.setChecked('#id_verified', true);
    await page.setChecked('#id_false_p', true);
    await page.click('input[name="_Finished"]');
    await expect(page.locator('.alert-danger').filter({ hasText: 'False positive findings cannot be verified.' }).first()).toBeVisible();
    const after = await dd.readFinding(f.id);
    expect(after.false_p).toBe(false);
    expect(after.active).toBe(true);
  });

  test('UC4-EXC2 a user without access to the product cannot open the close form', async ({ page, context }) => {
    const hidden = dd.SEED.products.hidden.finding;
    await context.clearCookies();
    await dd.login(page, 'outsider');
    const resp = await page.goto(`/finding/${hidden}/close`);
    expect([403, 404]).toContain(resp.status());
    expect((await dd.readFinding(hidden)).active).toBe(true);
  });
});
