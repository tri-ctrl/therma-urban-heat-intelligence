import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { openStudy, showStudyInspector, settleStudyMap } from './helpers/study';

test('global Concept B production entry, authentication and retained analytical pages', async ({ page }, info) => {
  test.skip(!process.env.BASE_URL, 'Requires the running production stack.');
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
  const failed: string[] = [];
  page.on('requestfailed', request => { if (!request.failure()?.errorText.includes('ERR_ABORTED')) failed.push(`${request.method()} ${new URL(request.url()).pathname}: ${request.failure()?.errorText}`); });
  page.on('response', response => { if (response.status() >= 400) failed.push(`${response.status()} ${new URL(response.url()).pathname}`); });
  const shot = async (name: string) => page.screenshot({ path: info.outputPath(`${name}.png`), fullPage: true });
  await page.goto('/');
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible({ timeout: 30000 });
  await shot('default-entry');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.locator('#username')).toBeVisible();
  await expect(page.locator('#kc-login')).toHaveCSS('background-color', 'rgb(20, 111, 104)');
  await page.getByRole('button', { name: 'Show password' }).click();
  await expect(page.locator('#password')).toHaveAttribute('type', 'text');
  await page.getByRole('button', { name: 'Hide password' }).click();
  await expect(page.locator('#password')).toHaveAttribute('type', 'password');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await shot('keycloak-login');
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations).toEqual([]);
  await page.locator('#username').fill('planner');
  await page.locator('#password').fill('incorrect-ui-acceptance');
  await page.locator('#kc-login').click();
  await expect(page.getByText('Invalid username or password.', { exact: true })).toBeVisible();
  await shot('keycloak-validation');
  await page.locator('#password').fill('local-planner-only');
  await page.locator('#kc-login').click();
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible({ timeout: 30000 });
  await shot('project-management');
  await openStudy(page);
  await settleStudyMap(page);
  await shot('real-explore');
  for (const mode of ['Understand', 'Act', 'Impact', 'Data & Science']) {
    await page.getByRole('navigation', { name: 'Research modes' }).getByRole('button', { name: mode, exact: true }).click();
    await showStudyInspector(page);
    await expect(page.getByRole('navigation', { name: 'Research modes' }).getByRole('button', { name: mode, exact: true })).toHaveAttribute('aria-pressed', 'true');
    await shot(`real-${mode.toLowerCase().replaceAll(' ', '-')}`);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  }
  expect(errors).toEqual([]);
  expect(failed).toEqual([]);
  await page.getByRole('button', { name: 'Sign out' }).click();
  const confirmLogout = page.getByRole('button', { name: 'Logout', exact: true });
  await expect.poll(async () => await confirmLogout.isVisible() || await page.getByRole('button', { name: 'Sign in', exact: true }).isVisible()).toBeTruthy();
  if (await confirmLogout.isVisible()) { await shot('logout-confirmation'); await confirmLogout.click(); }
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible({ timeout: 20000 });
  await expect(page.locator('.study-workspace')).toHaveCount(0);
  await shot('signed-out');
});

test('global Concept B synthetic presentation and evidence', async ({ page }, info) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const failed: string[] = [];
  page.on('requestfailed', request => { if (!request.failure()?.errorText.includes('ERR_ABORTED')) failed.push(`${request.method()} ${new URL(request.url()).pathname}: ${request.failure()?.errorText}`); });
  page.on('response', response => { if (response.status() >= 400) failed.push(`${response.status()} ${new URL(response.url()).pathname}`); });
  const shot = async (name: string) => page.screenshot({ path: info.outputPath(`${name}.png`), fullPage: true });
  await page.goto('/?demo=synthetic');
  await expect(page.locator('.study-workspace')).toBeVisible();
  await shot('synthetic-explore');
  await showStudyInspector(page);
  await expect(page.getByLabel('Selected area (synthetic)')).toBeVisible();
  await shot('synthetic-inspector');
  for (const mode of ['Understand', 'Act', 'Impact', 'Data & Science']) {
    await page.getByRole('button', { name: mode, exact: true }).click();
    await shot(`synthetic-${mode.toLowerCase().replaceAll(' ', '-')}`);
  }
  await page.getByRole('button', { name: 'View evidence for Surface temperature' }).click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await shot('synthetic-evidence');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(errors).toEqual([]);
  expect(failed).toEqual([]);
});

test('existing error, missing-session and empty states retain the shared identity', async ({ page }, info) => {
  test.skip(!process.env.BASE_URL, 'Requires production authentication and retained study.');
  test.setTimeout(90000);
  const shot = async (name: string) => page.screenshot({ path: info.outputPath(`${name}.png`), fullPage: true });
  await page.goto('/');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.locator('#username')).toBeVisible();
  await page.context().clearCookies();
  await page.locator('#username').fill('planner');
  await page.locator('#password').fill('local-planner-only');
  await page.locator('#kc-login').click();
  await expect(page.getByText(/Cookie not found|login attempt timed out|Restart login/i).first()).toBeVisible();
  await shot('keycloak-missing-session');
  await openStudy(page);
  let releaseLoading!: () => void;
  const hold = new Promise<void>(resolve => { releaseLoading = resolve; });
  await page.route('**/api/v1/study/snapshot?*', async route => { await hold; await route.continue(); });
  await page.reload();
  await expect(page.getByRole('status').filter({ hasText: 'Loading authorized study' })).toBeVisible();
  await shot('loading-study');
  releaseLoading();
  await expect(page.locator('[data-study-ready=true]')).toBeVisible();
  await page.unroute('**/api/v1/study/snapshot?*');
  // Deliberately controlled UI states; these responses are not scientific evidence.
  await page.route('**/api/v1/study/snapshot?*', route => route.fulfill({ status: 403, contentType: 'application/problem+json', body: JSON.stringify({ title: 'Access denied', detail: 'Access denied. This study is unavailable to your account.' }) }));
  await page.reload();
  await expect(page.getByRole('alert').filter({ hasText: 'Access denied' })).toBeVisible();
  await shot('access-denied-controlled');
  await page.unroute('**/api/v1/study/snapshot?*');
  await page.getByRole('button', { name: 'Retry study loading' }).click();
  await expect(page.locator('[data-study-ready=true]')).toBeVisible();
  await page.getByRole('button', { name: 'Sign out' }).click();
  const confirmLogout = page.getByRole('button', { name: 'Logout', exact: true });
  await expect.poll(async () => await confirmLogout.isVisible() || await page.getByRole('button', { name: 'Sign in', exact: true }).isVisible()).toBeTruthy();
  if (await confirmLogout.isVisible()) { await shot('logout-confirmation'); await confirmLogout.click(); }
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible({ timeout: 20000 });
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await page.locator('#username').fill('outsider');
  await page.locator('#password').fill('local-outsider-only');
  await page.locator('#kc-login').click();
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible({ timeout: 20000 });
  // The local outsider has retained integration projects; verify its actual isolation.
  await expect(page.getByRole('combobox', { name: 'Project', exact: true }).locator('option[value="1bdc93b0-c696-5843-8a44-a30d7af9987b"]')).toHaveCount(0);
  await page.route('**/api/v1/projects?*', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ items: [], nextCursor: null }) }));
  await page.evaluate(() => sessionStorage.clear());
  await page.reload();
  await expect(page.getByRole('combobox', { name: 'Project', exact: true })).toHaveValue('');
  await expect(page.getByText('No projects available', { exact: true })).toBeVisible();
  await expect(page.locator('.study-workspace')).toHaveCount(0);
  await shot('empty-projects-controlled');
});


test('REAL study identity and preferences survive the isolated anonymous demonstration', async ({ page }, info) => {
  test.skip(!process.env.BASE_URL, 'Requires the production retained study.');
  test.setTimeout(60000);
  await openStudy(page);
  await settleStudyMap(page);
  const aoi = await page.getByLabel('Selected AOI', { exact: true }).inputValue();
  const realPreferences = () => page.evaluate(() => Object.fromEntries(Object.entries(localStorage).filter(([key]) => key.startsWith('therma:map:v3:'))));
  const before = await realPreferences();
  const demoRequests: string[] = [];
  const record = (request: import('@playwright/test').Request) => { const path = new URL(request.url()).pathname; if (path.startsWith('/api/') || path.startsWith('/tiles/') || path.startsWith('/identity/')) demoRequests.push(path); };
  page.on('request', record);
  await page.getByRole('link', { name: 'Synthetic demo', exact: true }).click();
  await expect(page.getByText('SYNTHETIC DEMONSTRATION', { exact: true })).toBeVisible();
  await showStudyInspector(page);
  await page.getByLabel('Selected area (synthetic)').selectOption('park');
  await expect(page.getByTestId('metric-Surface temperature')).toHaveText('36.4°C');
  await page.getByRole('button', { name: 'Data & Science', exact: true }).click();
  await expect(page.getByText('No project datasets in this synthetic demo', { exact: true })).toBeVisible();
  expect(await realPreferences()).toEqual(before);
  expect(demoRequests).toEqual([]);
  page.off('request', record);
  await page.screenshot({ path: info.outputPath('isolated-demo.png'), fullPage: true });
  await page.getByRole('link', { name: 'Project workspace', exact: true }).click();
  await expect(page.locator('[data-study-ready=true]')).toBeVisible({ timeout: 30000 });
  await expect(page.getByLabel('Selected AOI', { exact: true })).toHaveValue(aoi);
  await expect(page.getByText('REAL · EXPLORATORY', { exact: true })).toBeVisible();
  await settleStudyMap(page);
  await page.screenshot({ path: info.outputPath('restored-real-study.png'), fullPage: true });
  await showStudyInspector(page);
  await settleStudyMap(page);
  await page.getByText('Research map & evidence exports', { exact: true }).click();
  const prepare = page.getByRole('button', { name: 'Prepare printable research view', exact: true });
  await prepare.click();
  const report = page.getByRole('dialog', { name: 'Printable research report', exact: true });
  await expect(report).toBeVisible();
  await expect(report.getByRole('heading', { name: 'THERMA research map', exact: true })).toBeFocused();
  await expect.poll(() => report.locator('img').evaluate(element => (element as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await report.screenshot({ path: info.outputPath('printable-research-dialog.png') });
  await page.keyboard.press('Escape');
  await expect(report).toHaveCount(0);
  await expect(prepare).toBeFocused();
});
