// UC3 Close a finding as mitigated (WF2)     owner: Member 2
// spec: docs/sqe/06_use_cases.md#uc3
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

const TEST_ID = dd.SEED.products.ra_on.test;

test.describe('UC3 Close a finding', () => {
  test.beforeEach(async ({ page }) => { await dd.login(page, 'staff'); });

  test('UC3-MAIN close with a reason note', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await page.goto(`/finding/${f.id}/close`);
    await page.fill('#id_entry', 'Fixed by parameterised query in release 2.4 (synthetic).');
    await page.click('input[type="submit"][value="Close Finding"]');
    await expect(page).toHaveURL(new RegExp(`/test/${TEST_ID}`));
    await dd.expectSuccess(page, 'Finding closed.');
    const after = await dd.readFinding(f.id);
    expect(after.active).toBe(false);
    expect(after.is_mitigated).toBe(true);
    expect(after.mitigated).not.toBeNull();
    expect(JSON.stringify(after.notes)).toContain('parameterised query');
  });

  test('UC3-ALT1 close from the finding page menu', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await page.goto(`/finding/${f.id}`);
    await dd.openFindingMenu(page);
    await page.getByRole('link', { name: /Close Finding/ }).click();
    await expect(page).toHaveURL(new RegExp(`/finding/${f.id}/close`));
    await page.fill('#id_entry', 'Closed via menu');
    await page.click('input[type="submit"][value="Close Finding"]');
    await dd.expectSuccess(page, 'Finding closed.');
    expect((await dd.readFinding(f.id)).is_mitigated).toBe(true);
  });

  test('UC3-ALT2 a product member (non-staff) can close a finding of an authorized product', async ({ page, context }) => {
    const f = await dd.createFinding({ active: true });
    await context.clearCookies();
    await dd.login(page, 'member');
    await page.goto(`/finding/${f.id}/close`);
    await page.fill('#id_entry', 'Closed by product analyst');
    await page.click('input[type="submit"][value="Close Finding"]');
    await dd.expectSuccess(page, 'Finding closed.');
    const after = await dd.readFinding(f.id);
    expect(after.active).toBe(false);
    expect(after.mitigated_by).toBe(dd.SEED.users.member.id);
  });

  test('UC3-EXC1 a blank (whitespace-only) reason is rejected with guidance', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await page.goto(`/finding/${f.id}/close`);
    await page.fill('#id_entry', '    ');
    await page.click('input[type="submit"][value="Close Finding"]');
    await expect(page.locator('.help-block').filter({ hasText: 'The reason for closing a finding is required' }).first()).toBeVisible();
    expect((await dd.readFinding(f.id)).active).toBe(true);
  });

  test('UC3-EXC2 a reason longer than 2400 characters is rejected', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await page.goto(`/finding/${f.id}/close`);
    await page.fill('#id_entry', 'R'.repeat(2401));     // programmatic fill bypasses maxlength
    await page.click('input[type="submit"][value="Close Finding"]');
    await expect(page.locator('.help-block').filter({ hasText: '2400' }).first()).toBeVisible();
    expect((await dd.readFinding(f.id)).active).toBe(true);
  });
});
