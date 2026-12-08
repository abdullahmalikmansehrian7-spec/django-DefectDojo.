// Section 3 - automated usability task tests (one per workflow) + keyboard-only test.
// owner: Member 3. These also count towards UC1/UC3 coverage.
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

const TEST_ID = dd.SEED.products.ra_on.test;

test.describe('Usability tasks', () => {
  test.beforeEach(async ({ page }) => { await dd.login(page, 'staff'); });

  test('USE-WF1 record a finding: task screen -> confirmation', async ({ page }) => {
    const title = dd.uniqueTitle('USE1');
    const started = Date.now();
    await page.goto(`/test/${TEST_ID}/add_findings`);
    await page.fill('#id_title', title);
    await page.selectOption('#id_severity', 'Medium');
    await dd.setMarkdown(page, 'description', 'Usability task data');
    await page.click('input[name="_Finished"]');
    await dd.expectSuccess(page, 'Finding added successfully.');
    test.info().annotations.push({ type: 'task-time-ms', description: String(Date.now() - started) });
    expect(await dd.findByTitle(title)).toHaveLength(1);
  });

  test('USE-WF2 close a finding: rejected value -> error explains -> correct -> confirmation', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await page.goto(`/finding/${f.id}/close`);
    // 1) value the business rule rejects: a closing reason that is only whitespace
    await page.fill('#id_entry', '   ');
    await page.click('input[type="submit"][value="Close Finding"]');
    const error = page.locator('.help-block');
    await expect(error).toBeVisible();
    // the message must say WHAT is wrong and HOW to fix it
    await expect(error).toContainText('reason for closing a finding is required');
    await expect(error).toContainText('text area');
    expect((await dd.readFinding(f.id)).active).toBe(true);
    // 2) correct the value and succeed
    await page.fill('#id_entry', 'Input validation added; verified by retest.');
    await page.click('input[type="submit"][value="Close Finding"]');
    await dd.expectSuccess(page, 'Finding closed.');
    expect((await dd.readFinding(f.id)).is_mitigated).toBe(true);
  });

  test('USE-KB close form is fully operable by keyboard in a logical order', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await page.goto(`/finding/${f.id}/close`);
    // start from the top of the document and Tab until the first form field receives focus
    await page.locator('body').focus();
    const order = [];
    for (let i = 0; i < 250; i += 1) {   // the side navigation has many links
      await page.keyboard.press('Tab');
      const id = await page.evaluate(() => {
        const el = document.activeElement;
        if (!el) return null;
        if (el.matches('input[type="submit"][value="Close Finding"]')) return 'SUBMIT';
        return el.id || null;
      });
      if (id && ['id_entry', 'id_false_p', 'id_out_of_scope', 'id_duplicate', 'SUBMIT'].includes(id) && !order.includes(id)) {
        order.push(id);
        if (id === 'id_entry') await page.keyboard.type('Closed using the keyboard only.');
      }
      if (id === 'SUBMIT') break;
    }
    // required field first, optional reason flags next, submit last
    expect(order).toEqual(['id_entry', 'id_false_p', 'id_out_of_scope', 'id_duplicate', 'SUBMIT']);
    await page.keyboard.press('Enter');                    // submit with the keyboard
    await dd.expectSuccess(page, 'Finding closed.');
    expect((await dd.readFinding(f.id)).active).toBe(false);
  });
});
