import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('real COG and PostGIS tiles render in MapLibre with accessible evidence', async ({ page }) => {
  test.skip(!process.env.THERMA_REAL_TILES_UI, 'Requires the exact existing approved REAL LST and published COG run.');
  test.setTimeout(120_000);
  const tileResponses: { url: string; status: number; bytes: number }[] = [];
  page.on('response', response => { if (/\/api\/v1\/tiles\/(raster|vector)\//.test(response.url())) void response.body().then(body => tileResponses.push({ url: response.url(), status: response.status(), bytes: body.length })).catch(() => {}); });
  await page.goto('/?workspace=projects');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await page.locator('#username').fill('planner'); await page.locator('#password').fill('local-planner-only'); await page.locator('#kc-login').click();
  await expect(page.getByRole('button', { name: 'Sign out', exact: true })).toBeVisible({ timeout: 20_000 });
  const project = page.getByRole('combobox', { name: 'Project', exact: true });
  await expect(project).toBeEnabled({ timeout: 20_000 });
  const projectId = '1bdc93b0-c696-5843-8a44-a30d7af9987b';
  while (await project.locator(`option[value="${projectId}"]`).count() === 0) await page.getByRole('button', { name: 'Load more projects' }).click();
  await project.selectOption(projectId);
  await page.getByLabel('Selected AOI', { exact: true }).selectOption('e7f78f70-39ff-5d76-bdaa-a7a4ca14ceaf');
  const layers = page.getByRole('region', { name: 'Observed surface temperature layers' });
  await expect(layers).toContainText('708 accepted of 1055 AOI cells', { timeout: 30_000 });
  await expect.poll(() => tileResponses.some(r => r.url.includes('/raster/') && r.status === 200 && r.bytes > 100), { timeout: 30_000 }).toBe(true);
  await page.getByLabel('100 m QA cell outlines', { exact: true }).check();
  await expect.poll(() => tileResponses.some(r => r.url.includes('/vector/') && r.status === 200 && r.bytes > 0), { timeout: 30_000 }).toBe(true);
  await expect(page.getByRole('region', { name: 'AOI map', exact: true })).toHaveAttribute('data-map-ready', 'true');
  await page.getByText('Accessible LST cell table', { exact: true }).click();
  await expect(layers.getByRole('table')).toContainText('Unavailable');
  await expect(layers.getByRole('table')).toContainText('MIXED_AOI_BOUNDARY');
  await page.getByRole('button', { name: 'Next cell page' }).click();
  await expect(layers.getByRole('table')).toContainText('Accepted');
  for (const title of ['Who is affected?', 'What can we change?', 'What if we intervene?', 'Where should we invest first?', 'Did the intervention work?']) {
    await page.getByRole('button', { name: new RegExp(title.replace('?', '\\?')) }).click();
    await expect(page.getByLabel('Selected AOI', { exact: true })).toHaveValue('e7f78f70-39ff-5d76-bdaa-a7a4ca14ceaf');
    await expect(page.getByLabel('100 m QA cell outlines', { exact: true })).toBeChecked();
  }
  await page.getByRole('button', { name: 'Map layer evidence', exact: true }).click();
  await expect(page.getByLabel('Map layer manifest', { exact: true })).toContainText('COG_PREPARE');
  await expect(page.getByLabel('Map layer manifest', { exact: true })).toContainText('NOT_PERFORMED');
  await expect(page.getByLabel('Map layer manifest', { exact: true })).not.toContainText('s3://');
  expect(tileResponses.every(r => r.status === 200)).toBe(true);
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: `test-results/tiles-${test.info().project.name}.png`, fullPage: true });
  await page.route('**/api/v1/tiles/raster/**', route => route.fulfill({ status: 503, contentType: 'application/problem+json', body: '{"title":"Tile unavailable"}' }));
  await page.getByLabel('LST raster', { exact: true }).uncheck(); await page.getByLabel('LST raster', { exact: true }).check();
  await expect(page.getByText('Map or tile unavailable.', { exact: false })).toBeVisible({ timeout: 20_000 });
  await expect(layers.getByRole('table')).toBeVisible();
});
