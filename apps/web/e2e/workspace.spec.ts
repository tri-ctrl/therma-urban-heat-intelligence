import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { showStudyInspector } from './helpers/study';

const questions = ['Why is it hot?', 'Who is affected?', 'What can we change?', 'What if we intervene?', 'Where should we invest first?', 'Did the intervention work?'];
test('same-origin proxies reach the real API and tile dependency checks', async ({ request }) => {
  test.skip(!process.env.BASE_URL, 'Requires the production nginx service and dependency stack.');
  const api = await request.get('/api/health/readiness');
  expect(api.status()).toBe(200);
  expect((await api.json()).status).toBe('UP');
  const tiles = await request.get('/tiles/ready');
  expect(tiles.status()).toBe(200);
  expect((await tiles.json()).functional_ready).toBe(false);
});
test('selected area, layers, Simple/Expert and synthetic mode persist across all questions', async ({ page }) => {
  await page.goto('/?demo=synthetic');
  await showStudyInspector(page);
  await page.getByLabel('Selected area (synthetic)').selectOption('park');
  const nav = page.getByRole('navigation', { name: 'Six intelligence questions' });
  for (const question of questions) {
    await nav.getByRole('button', { name: question, exact: false }).click();
    await expect(page.getByRole('heading', { name: question, exact: true })).toBeVisible();
    await expect(page.getByLabel('Selected area (synthetic)')).toHaveValue('park');
    await expect(page.getByTestId('metric-Surface temperature')).toHaveText('36.4°C');
    await expect(page.getByText('SYNTHETIC DEMONSTRATION')).toBeVisible();
  }
  if (!(await page.getByRole('complementary', { name: 'Layer manager' }).isVisible())) await page.getByRole('navigation', { name: 'Workspace panels' }).getByRole('button', { name: 'Layers', exact: true }).click();
  await page.getByRole('group', { name: 'Map layers' }).getByRole('button', { name: 'Vegetation', exact: true }).click();
  await page.getByRole('button', { name: 'Expert view', exact: true }).click();
  await expect(page.getByTestId('metric-Surface temperature')).toHaveText('36.4°C');
  await page.reload();
  await showStudyInspector(page);
  await expect(page.getByLabel('Selected area (synthetic)')).toHaveValue('park');
  await expect(page.getByRole('button', { name: 'Simple view' })).toHaveAttribute('aria-pressed', 'true');
  await page.getByRole('button', { name: 'Data & Science', exact: true }).click();
  await expect(page.getByText('No project datasets in this synthetic demo')).toBeVisible();
  await expect(page.getByText('SYNTHETIC DEMONSTRATION')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  const map = await page.locator('.study-map-stage').boundingBox();
  expect(map!.height).toBeGreaterThan(page.viewportSize()!.height * .5);
  expect(map!.width).toBeGreaterThan(page.viewportSize()!.width * .5);
});

test('keyboard workflow, modal focus, contrast, responsive layout and reduced motion', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/?demo=synthetic');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Skip to study workspace' })).toBeFocused();
  await page.keyboard.press('Enter');
  await showStudyInspector(page);
  const area = page.getByLabel('Selected area (synthetic)');
  await area.focus();
  await page.keyboard.press('Home');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  const evidence = page.getByRole('button', { name: 'View evidence for Surface temperature' });
  await evidence.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Close evidence' })).toBeFocused();
  await page.keyboard.press('Tab');
  expect(await page.evaluate(() => !!document.activeElement?.closest('dialog'))).toBe(true);
  const findings = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(findings.violations).toEqual([]);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(evidence).toBeFocused();
  expect(await evidence.evaluate(element => getComputedStyle(element).transitionDuration)).toBe('0s');
  const shell = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(shell.violations).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: test.info().outputPath('workspace.png'), fullPage: true });
});
