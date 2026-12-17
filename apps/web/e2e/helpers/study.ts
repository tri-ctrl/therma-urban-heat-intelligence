import { expect } from '@playwright/test';
const projectId = '1bdc93b0-c696-5843-8a44-a30d7af9987b';
const aoiId = 'e7f78f70-39ff-5d76-bdaa-a7a4ca14ceaf';
export async function openStudy(page: import('@playwright/test').Page) {
  await page.goto('/');
  const project = page.getByRole('combobox', { name: 'Project', exact: true }); const signIn = page.getByRole('button', { name: 'Sign in', exact: true });
  await expect.poll(async () => (await project.count()) && await project.isEnabled() || await signIn.isVisible() || await page.locator('.project-connection > summary').isVisible(), { timeout: 30000 }).toBeTruthy();
  if (await signIn.isVisible()) {
    await signIn.click();
    await expect.poll(async () => await page.locator('#username').isVisible() || (await project.count()) && await project.isEnabled(), { timeout: 30000 }).toBeTruthy();
    if (await page.locator('#username').isVisible()) { await page.locator('#username').fill('planner'); await page.locator('#password').fill('local-planner-only'); await page.locator('#kc-login').click(); }
  }
  const connection = page.locator('.project-connection');
  if (await connection.count() && !(await connection.evaluate(e => (e as HTMLDetailsElement).open))) await connection.locator(':scope > summary').click();
  await expect(project).toBeEnabled({ timeout: 20000 });
  while (!(await project.locator(`option[value="${projectId}"]`).count())) await page.getByRole('button', { name: 'Load more projects' }).click();
  await project.selectOption(projectId); await page.getByLabel('Selected AOI', { exact: true }).selectOption(aoiId);
  await expect(page.locator('[data-study-ready=true]')).toBeVisible({ timeout: 30000 });
  if (await connection.evaluate(e => (e as HTMLDetailsElement).open)) await connection.locator(':scope > summary').click();
}
export async function showStudyLayers(page: import('@playwright/test').Page) {
  const layers = page.getByRole('complementary', { name: 'Layer manager' });
  if (!(await layers.isVisible())) await page.getByRole('navigation', { name: 'Workspace panels' }).getByRole('button', { name: 'Layers', exact: true }).click();
  const sources = layers.locator('.study-sources');
  if (!(await sources.evaluate(element => (element as HTMLDetailsElement).open))) await sources.locator('summary').click();
}
export async function showStudyInspector(page: import('@playwright/test').Page) {
  if (!(await page.getByRole('complementary', { name: 'Feature inspector' }).isVisible())) await page.getByRole('navigation', { name: 'Workspace panels' }).getByRole('button', { name: 'Inspector', exact: true }).click();
}

export async function hideStudyPanels(page: import('@playwright/test').Page) {
  for (const name of ['Collapse layers', 'Collapse inspector']) {
    const button = page.getByRole('button', { name, exact: true });
    if (await button.isVisible()) await button.click();
  }
}

export async function settleStudyMap(page: import('@playwright/test').Page) {
  await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
  await expect(page.locator('.study-map-stage > .project-map')).toHaveAttribute('data-map-idle', 'true', { timeout: 30000 });
}
