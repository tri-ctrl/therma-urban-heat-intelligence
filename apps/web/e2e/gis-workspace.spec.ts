import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { openStudy, showStudyLayers, showStudyInspector } from './helpers/study';
test('real connected workspace retains exact source and map across research modes', async ({ page }) => {
  test.skip(!process.env.THERMA_REAL_GIS_UI, 'Requires retained approved REAL publications.'); test.setTimeout(120000);
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message)); await openStudy(page);
  const workspace = page.locator('.study-workspace');
  await expect(workspace).toContainText('REAL · EXPLORATORY'); await expect(page.getByRole('region', { name: 'AOI map', exact: true })).toHaveAttribute('data-map-ready', 'true', { timeout: 20000 });
  await showStudyLayers(page);
  const thermal = page.getByRole('combobox', { name: 'Thermal observation', exact: true }); const options = thermal.locator('option');
  await expect(options).toHaveCount(6); const source = await options.filter({ hasText: '2023-09-24' }).getAttribute('value'); await thermal.selectOption(source!);
  const map = page.locator('.study-map-stage canvas'); await map.evaluate(e => e.setAttribute('data-persistence-probe', 'same-map'));
  for (const mode of ['Understand', 'Act', 'Impact', 'Data & Science', 'Explore']) {
    await page.getByRole('navigation', { name: 'Research modes' }).getByRole('button', { name: mode, exact: true }).click();
    await showStudyLayers(page);
    await expect(thermal).toHaveValue(source!); await expect(map).toHaveAttribute('data-persistence-probe', 'same-map');
  }
  await expect(workspace).toContainText('Comparability DRAFT');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations).toEqual([]);
  await workspace.screenshot({ path: test.info().outputPath('gis-workspace.png') });
  await showStudyInspector(page);
  await page.getByRole('button', { name: /^Hotspot 1/ }).click();
  const profile = page.getByRole('region', { name: 'Selected hotspot profile', exact: true });
  await expect(profile).toContainText('2023-09-24T06:46:36.654178Z', { timeout: 30000 });
  await expect(profile).toContainText('SUITABLE_CANOPY_DATA_UNAVAILABLE');
  await page.getByRole('button', { name: 'Who is affected?', exact: true }).click();
  await expect(profile).toContainText('2023-09-30T07:02:46.869000Z');
  await workspace.screenshot({ path: test.info().outputPath('gis-profile.png') });
  await page.route('**/api/v1/study/analysis**', r => r.fulfill({ status: 503, contentType: 'application/problem+json', body: JSON.stringify({ detail: 'Selected profile unavailable for acceptance test' }) }));
  await page.getByRole('combobox', { name: 'Context buffer', exact: true }).selectOption('500'); await expect(profile.getByRole('alert')).toContainText('Selected profile unavailable for acceptance test');
  await page.unroute('**/api/v1/study/analysis**'); await profile.getByRole('button', { name: 'Refresh hotspot profile' }).click();
  await expect(profile).toContainText('2023-09-24T06:46:36.654178Z'); expect(errors).toEqual([]);
});
