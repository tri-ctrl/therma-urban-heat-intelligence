import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
test('each selected finding exposes exact lineage, limitations and authenticated source evidence', async ({ page }) => {
  test.skip(!process.env.THERMA_REAL_EVIDENCE_UI, 'Requires retained real sources.'); test.setTimeout(120_000);
  await page.goto('/?workspace=projects'); await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await page.locator('#username').fill('planner'); await page.locator('#password').fill('local-planner-only'); await page.locator('#kc-login').click();
  await expect(page.getByRole('button', { name: 'Sign out', exact: true })).toBeVisible({ timeout: 20_000 });
  const project = page.getByRole('combobox', { name: 'Project', exact: true }); await expect(project).toBeEnabled({ timeout: 20_000 });
  const id = '1bdc93b0-c696-5843-8a44-a30d7af9987b';
  while (await project.locator(`option[value="${id}"]`).count() === 0) await page.getByRole('button', { name: 'Load more projects' }).click();
  await project.selectOption(id); await page.getByLabel('Selected AOI', { exact: true }).selectOption('e7f78f70-39ff-5d76-bdaa-a7a4ca14ceaf');
  const summary = page.getByText('Evidence for profile LST', { exact: true });
  await expect(summary).toBeVisible({ timeout: 30_000 }); await summary.click();
  const detail = page.locator('details').filter({ has: page.getByText('Evidence for profile LST', { exact: true }) });
  await expect(detail).toContainText('Maturity EXPLORATORY');
  await expect(detail.getByLabel('Evidence and limitations for profile LST')).toContainText('2023-09-24T06:46:36.654178Z');
  await expect(detail.getByLabel('Evidence and limitations for profile LST')).toContainText('NOT_ESTABLISHED');
  await expect(detail).toContainText('methodology agreement do not establish statistical confidence');
  await page.route('**/api/v1/runs/*/manifest', route => route.fulfill({ status: 503, contentType: 'application/problem+json', body: '{"detail":"Source manifest temporarily unavailable"}' }));
  await detail.getByRole('button', { name: /Read source manifest/ }).click();
  await expect(detail.getByRole('alert')).toContainText('Source manifest temporarily unavailable');
  await page.unroute('**/api/v1/runs/*/manifest');
  await detail.getByRole('button', { name: /Read source manifest/ }).click();
  await expect(detail.getByLabel('Source manifest for profile LST')).toContainText('COG_PREPARE');
  await expect(detail.getByLabel('Source manifest for profile LST')).toContainText('2023-09-24T06:46:36.654178Z');
  for (const label of ['profile NDVI', 'sampled-date persistence', 'historical land cover and missing canopy', 'mapped spatial association', 'unavailable vegetation relationship and driver model', 'population availability and unknown occupancy']) {
    await expect(page.getByText(`Evidence for ${label}`, { exact: true })).toBeVisible();
  }
  await page.getByText('Evidence for population availability and unknown occupancy', { exact: true }).click();
  await expect(page.getByLabel('Evidence and limitations for population availability and unknown occupancy')).toContainText('LICENSED_DATED_POPULATION_COUNT_GRID_UNAVAILABLE');
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await detail.screenshot({ path: `test-results/evidence-${test.info().project.name}.png` });
});
