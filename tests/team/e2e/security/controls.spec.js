// Section 4 - verification of two security controls through normal application use,
// corroborated against dojo/settings/settings.dist.py at the baseline commit:
//   SC-1 session cookie attributes  (DD_SESSION_COOKIE_HTTPONLY=True, DD_SESSION_COOKIE_SAMESITE="Lax",
//        DD_SESSION_COOKIE_SECURE=False by default, DD_SESSION_COOKIE_AGE=1209600)
//   SC-2 CSRF protection on state-changing UI actions (Django CsrfViewMiddleware)
//   SC-3 logout invalidates the server-side session
const fs = require('fs');
const path = require('path');
const { test, expect } = require('@playwright/test');
const dd = require('../helpers/dd');

const OUT = path.join(__dirname, '..', '..', 'reports', 'security');

test.describe('Security controls', () => {
  test('SC-1 session cookie attributes', async ({ page, context }) => {
    await dd.login(page, 'staff');
    const cookies = await context.cookies();
    const session = cookies.find((c) => c.name === 'sessionid');
    const csrf = cookies.find((c) => c.name === 'csrftoken');
    fs.mkdirSync(OUT, { recursive: true });
    fs.writeFileSync(path.join(OUT, 'cookies.json'), JSON.stringify({ session: session && { ...session, value: '[redacted]' }, csrf: csrf && { ...csrf, value: '[redacted]' } }, null, 2));
    expect(session, 'session cookie set').toBeTruthy();
    expect(session.httpOnly).toBe(true);                 // not readable by page scripts (XSS impact)
    expect(session.sameSite).toBe('Lax');                // cross-site POSTs do not carry the session
    const lifetimeDays = (session.expires - Date.now() / 1000) / 86400;
    expect(lifetimeDays).toBeLessThanOrEqual(14.01);      // SESSION_COOKIE_AGE = 14 days
    // Observation (not asserted): session.secure is false on this HTTP deployment -> finding SEC-02
    test.info().annotations.push({ type: 'observation', description: `secure=${session.secure} lifetimeDays=${lifetimeDays.toFixed(2)}` });
  });

  test('SC-2 a state-changing POST without a CSRF token is refused and changes nothing', async ({ page }) => {
    const f = await dd.createFinding({ active: true });
    await dd.login(page, 'staff');
    const resp = await page.request.post(`/finding/${f.id}/close`, {
      form: { entry: 'csrf probe' }, maxRedirects: 0,
    });
    expect(resp.status()).toBe(403);
    expect((await dd.readFinding(f.id)).active).toBe(true);
  });

  test('SC-3 after logout the old session cookie no longer opens protected pages', async ({ page, context }) => {
    await dd.login(page, 'staff');
    const old = (await context.cookies()).find((c) => c.name === 'sessionid');
    await page.goto('/logout');
    await context.clearCookies();
    await context.addCookies([{ ...old }]);
    await page.goto('/finding/open');
    await expect(page).toHaveURL(/\/login/);
  });
});
