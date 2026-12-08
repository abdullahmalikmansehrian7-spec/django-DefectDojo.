// UC1 Record a finding manually (WF1)            owner: Member 1
// Use case specification: docs/sqe/06_use_cases.md#uc1
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

const TEST_ID = dd.SEED.products.ra_on.test;

async function openAddForm(page) {
  await page.goto(`/test/${TEST_ID}/add_findings`);
  await expect(page.locator('form#add_finding')).toBeVisible();
}

async function fillRequired(page, title, severity = 'High') {
  await page.fill('#id_title', title);
  await page.selectOption('#id_severity', severity);
  await dd.setMarkdown(page, 'description', 'Stored XSS in the comment field (synthetic).');
}

test.describe('UC1 Record a finding', () => {
  test.beforeEach(async ({ page }) => { await dd.login(page, 'staff'); });

  test('UC1-MAIN record an active High finding and see it in the test', async ({ page }) => {
    const title = dd.uniqueTitle('UC1');
    await openAddForm(page);
    await fillRequired(page, title);
    await page.setChecked('#id_active', true);
    await page.click('input[name="_Finished"]');
    await dd.expectSuccess(page, 'Finding added successfully.');
    await expect(page.locator('body')).toContainText(title);
    // postconditions on the shared record
    const [f] = await dd.findByTitle(title);
    expect(f).toBeTruthy();
    expect(f.active).toBe(true);
    expect(f.severity).toBe('High');
    expect(f.numerical_severity).toBe('S1');          // BR5 derived
    expect(f.sla_expiration_date).not.toBeNull();     // BR5 SLA set (30 days for High)
  });

  test('UC1-ALT1 "Add Another Finding" keeps the user on a fresh form', async ({ page }) => {
    const title = dd.uniqueTitle('UC1A1');
    await openAddForm(page);
    await fillRequired(page, title, 'Low');
    await page.click('input[type="submit"][value="Add Another Finding"]');
    await dd.expectSuccess(page, 'Finding added successfully.');
    await expect(page).toHaveURL(new RegExp(`/test/${TEST_ID}/add_findings`));
    await expect(page.locator('#id_title')).toHaveValue('');
    const [f] = await dd.findByTitle(title);
    expect(f.severity).toBe('Low');
  });

  test('UC1-ALT2 record an inactive, unverified finding for later triage', async ({ page }) => {
    const title = dd.uniqueTitle('UC1A2');
    await openAddForm(page);
    await fillRequired(page, title, 'Info');
    await page.setChecked('#id_active', false);
    await page.setChecked('#id_verified', false);
    await page.click('input[name="_Finished"]');
    await dd.expectSuccess(page, 'Finding added successfully.');
    const [f] = await dd.findByTitle(title);
    expect(f.active).toBe(false);
    expect(f.verified).toBe(false);
    expect(f.sla_expiration_date).toBeNull();         // Info has no SLA
  });

  test('UC1-EXC1 active + duplicate is rejected with the BR2 message', async ({ page }) => {
    const title = dd.uniqueTitle('UC1E1');
    await openAddForm(page);
    await fillRequired(page, title);
    await page.setChecked('#id_active', true);
    await page.setChecked('#id_duplicate', true);
    await page.click('input[name="_Finished"]');
    await expect(page.locator('.alert-danger').filter({ hasText: 'Duplicate findings cannot be verified or active' }).first()).toBeVisible();
    expect(await dd.findByTitle(title)).toHaveLength(0);   // nothing persisted
  });

  test('UC1-EXC2 missing description is blocked before submit', async ({ page }) => {
    const title = dd.uniqueTitle('UC1E2');
    await openAddForm(page);
    await page.fill('#id_title', title);
    await page.selectOption('#id_severity', 'Medium');
    let dialogText = '';
    page.once('dialog', async (d) => { dialogText = d.message(); await d.dismiss(); });
    await page.click('input[name="_Finished"]');
    await expect.poll(() => dialogText).toContain('Please fill in all the required fields');
    await expect(page).toHaveURL(new RegExp(`/test/${TEST_ID}/add_findings`));
    expect(await dd.findByTitle(title)).toHaveLength(0);
  });
});
