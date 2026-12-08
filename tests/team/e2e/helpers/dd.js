// Shared helpers for the DefectDojo Playwright tests.
// API calls are used only for test SETUP and for POSTCONDITION read-back; every flow under
// test is driven through the browser UI.
const fs = require('fs');
const path = require('path');
const { expect, request: pwRequest } = require('@playwright/test');

const BASE_URL = process.env.DD_BASE_URL || 'http://localhost:8080';
const SEED = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'setup', '.seed.json'), 'utf8'));

let counter = 0;
function uniqueTitle(prefix = 'E2E') {
  counter += 1;
  // upper case: DefectDojo title-cases titles on save, which leaves all-caps words unchanged
  return `${prefix} ${Date.now().toString(36).toUpperCase()}-${counter}`;
}

async function api(role = 'staff') {
  return pwRequest.newContext({
    baseURL: BASE_URL,
    extraHTTPHeaders: { Authorization: `Token ${SEED.users[role].token}`, Accept: 'application/json' },
  });
}

/** Create a finding through the API (setup only). */
async function createFinding(overrides = {}, product = 'ra_on') {
  const ctx = await api('staff');
  const body = {
    test: SEED.products[product].test,
    title: uniqueTitle('E2E'),
    severity: 'High',
    numerical_severity: 'S1',
    description: 'Synthetic finding created by the SQE E2E suite',
    active: true,
    verified: false,
    found_by: [SEED.test_type_id],
    ...overrides,
  };
  const resp = await ctx.post('/api/v2/findings/', { data: body });
  expect(resp.status(), await resp.text()).toBe(201);
  const json = await resp.json();
  await ctx.dispose();
  return json;
}

async function closeFindingApi(id, body = {}) {
  const ctx = await api('staff');
  const resp = await ctx.post(`/api/v2/findings/${id}/close/`, { data: body });
  expect(resp.status()).toBe(200);
  await ctx.dispose();
}

/** Postcondition read-back of the shared record. */
async function readFinding(id, role = 'staff') {
  const ctx = await api(role);
  const resp = await ctx.get(`/api/v2/findings/${id}/`);
  expect(resp.status()).toBe(200);
  const json = await resp.json();
  await ctx.dispose();
  return json;
}

async function findByTitle(title, product = 'ra_on') {
  const ctx = await api('staff');
  const resp = await ctx.get('/api/v2/findings/', { params: { test: SEED.products[product].test, title } });
  const json = await resp.json();
  await ctx.dispose();
  return json.results;
}

async function login(page, role = 'staff') {
  await page.goto('/login');
  await page.fill('#id_username', SEED.users[role].username);
  await page.fill('#id_password', SEED.password);
  await page.click('button[type="submit"]');
  await expect(page).not.toHaveURL(/\/login/);
}

/** Fill a textarea that DefectDojo upgrades to an EasyMDE (CodeMirror) editor. */
async function setMarkdown(page, name, text) {
  await page.evaluate(({ name, text }) => {
    const ta = document.querySelector(`textarea[name="${name}"]`);
    const wrapper = ta && ta.closest('.EasyMDEContainer');
    const cm = wrapper && wrapper.querySelector('.CodeMirror');
    if (cm && cm.CodeMirror) {
      cm.CodeMirror.setValue(text);
      cm.CodeMirror.save();
    }
    ta.value = text;
  }, { name, text });
}

async function expectSuccess(page, text) {
  await expect(page.locator('.alert-success, .alert.alert-success').filter({ hasText: text }).first()).toBeVisible();
}

async function openFindingMenu(page) {
  await page.click('#dropdownMenu1');
}

module.exports = {
  BASE_URL, SEED, uniqueTitle, api, createFinding, closeFindingApi, readFinding, findByTitle,
  login, setMarkdown, expectSuccess, openFindingMenu,
};
