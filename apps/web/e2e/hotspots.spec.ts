import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('published exploratory persistence retains scope, real dates, counts, missing values and evidence', async ({ page }) => {
  test.skip(!process.env.THERMA_REAL_HOTSPOTS_UI, 'Requires the retained approved local A02 run.');
  test.setTimeout(120_000);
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
  const region = page.getByRole('region', { name: 'Exploratory urban-relative persistence', exact: true });
  await expect(region).toContainText('708 cells with persistence of 1055', { timeout: 30_000 });
  await expect(region).toContainText('79.21% valid AOI area');
  await expect(region).toContainText('5 distinct observations');
  await expect(region).toContainText('3 components (13 cells)');
  await expect(region).toContainText('Weather comparability NOT_ESTABLISHED');
  await expect(region).toContainText('Independent validation NOT_PERFORMED');
  await region.getByText('Accessible persistence cell table', { exact: true }).click();
  await expect(region.getByRole('table')).toContainText('Unavailable');
  await expect(region.getByRole('table')).toContainText('INSUFFICIENT_COMPARABLE_OBSERVATIONS');
  await expect(region.getByRole('table')).toContainText('5 (5 observations)');
  await region.getByRole('button', { name: 'Persistence source evidence' }).click();
  await expect(region.getByLabel('Persistence manifest')).toContainText('6fadf204-63ad-4a37-bb4b-9b21a1456e8b');
  await expect(region.getByLabel('Persistence manifest')).toContainText('URBAN_RELATIVE');
  await expect(region.getByLabel('Persistence manifest')).not.toContainText('s3://');
  for (const title of ['Who is affected?', 'What can we change?', 'What if we intervene?', 'Where should we invest first?', 'Did the intervention work?']) {
    await page.getByRole('button', { name: new RegExp(title.replace('?', '\\?')) }).click();
    await expect(page.getByLabel('Selected AOI', { exact: true })).toHaveValue('e7f78f70-39ff-5d76-bdaa-a7a4ca14ceaf');
    await expect(region).toContainText('708 cells with persistence of 1055');
  }
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: `test-results/hotspots-${test.info().project.name}.png`, fullPage: true });
  await page.route('**/api/v1/hotspots/layers**', route => route.fulfill({ status: 503, contentType: 'application/problem+json', body: '{"detail":"Persistence unavailable for test"}' }));
  await region.getByRole('button', { name: 'Refresh persistence evidence' }).click();
  await expect(region.getByRole('alert')).toContainText('Persistence unavailable for test');
  await expect(region.getByRole('button', { name: 'Refresh persistence evidence' })).toBeEnabled();
});
