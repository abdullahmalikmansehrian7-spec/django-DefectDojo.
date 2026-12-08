// UC5 Reopen a closed finding (WF2)        owner: Member 3
// spec: docs/sqe/06_use_cases.md#uc5
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

async function reopenViaMenu(page, id) {
  await page.goto(`/finding/${id}`);
  await dd.openFindingMenu(page);
  await page.getByRole('link', { name: /Open Finding/ }).click();
  await dd.expectSuccess(page, 'Finding Reopened.');
}

test.describe('UC5 Reopen a finding', () => {
  test.beforeEach(async ({ page }) => { await dd.login(page, 'staff'); });

  test('UC5-MAIN reopen a mitigated finding', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await dd.closeFindingApi(f.id, { note: 'closed for UC5' });
    await reopenViaMenu(page, f.id);
    const after = await dd.readFinding(f.id);
    expect(after.active).toBe(true);
    expect(after.is_mitigated).toBe(false);
    expect(after.mitigated).toBeNull();
  });

  test('UC5-ALT1 reopen, then close again (round trip)', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await dd.closeFindingApi(f.id, {});
    await reopenViaMenu(page, f.id);
    await page.goto(`/finding/${f.id}/close`);
    await page.fill('#id_entry', 'Regression fixed again');
    await page.click('input[type="submit"][value="Close Finding"]');
    await dd.expectSuccess(page, 'Finding closed.');
    expect((await dd.readFinding(f.id)).is_mitigated).toBe(true);
  });

  test('UC5-ALT2 reopening a risk-accepted, mitigated finding removes the acceptance', async ({ page }) => {
    const f = await dd.createFinding({ active: false, risk_accepted: true });
    await dd.closeFindingApi(f.id, {});
    await reopenViaMenu(page, f.id);
    const after = await dd.readFinding(f.id);
    expect(after.risk_accepted).toBe(false);
    expect(after.active).toBe(true);
  });

  test('UC5-EXC1 reopening a finding closed as DUPLICATE must not create an active duplicate (BR2)', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await dd.closeFindingApi(f.id, { duplicate: true });
    await reopenViaMenu(page, f.id);
    const after = await dd.readFinding(f.id);
    // Specified: the BR2 invariant holds after every state change.
    expect(after.active && after.duplicate, 'DEF-04: reopen produced an active duplicate').toBe(false);
  });

  test('UC5-EXC2 a user without access cannot reopen', async ({ page, context }) => {
    const hidden = await dd.createFinding({ active: true }, 'hidden');   // product the outsider cannot see
    await dd.closeFindingApi(hidden.id, {});
    await context.clearCookies();
    await dd.login(page, 'outsider');
    const resp = await page.goto(`/finding/${hidden.id}`);
    expect([403, 404]).toContain(resp.status());
    // a direct POST (no form, no permission) is refused as well
    const post = await page.request.post(`/finding/${hidden.id}/open`);
    expect([403, 404]).toContain(post.status());
    expect((await dd.readFinding(hidden.id)).is_mitigated).toBe(true);
  });
});
