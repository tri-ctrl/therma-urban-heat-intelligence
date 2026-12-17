import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { writeFileSync } from 'node:fs';
import { settleStudyMap, showStudyInspector } from './helpers/study';

const realProject = '1bdc93b0-c696-5843-8a44-a30d7af9987b';
const realAoi = 'e7f78f70-39ff-5d76-bdaa-a7a4ca14ceaf';
async function signIn(page: Page) {
  await page.goto('/?workspace=projects');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.locator('#username')).toBeVisible();
  await page.locator('#username').fill('planner');
  await page.locator('#password').fill('local-planner-only');
  await page.locator('#kc-login').click();
  await expect(page.getByRole('combobox', { name: 'Project', exact: true })).toBeEnabled({ timeout: 30000 });
}

test('project library, existing REAL study, operations and shared workspace navigation', async ({ page }, info) => {
  test.skip(!process.env.BASE_URL, 'Requires the existing production stack.');
  test.setTimeout(120000);
  const errors: string[] = [], failed: string[] = [], writes: string[] = [], assets = new Set<string>();
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
  page.on('response', response => {
    const path = new URL(response.url()).pathname;
    if (response.status() >= 400) failed.push(`${response.status()} ${path}`);
    if (/\/assets\/.*\.(css|js)$/.test(path)) assets.add(path);
  });
  page.on('requestfailed', request => { if (!request.failure()?.errorText.includes('ERR_ABORTED')) failed.push(new URL(request.url()).pathname); });
  page.on('request', request => { if (new URL(request.url()).pathname.startsWith('/api/') && request.method() !== 'GET') writes.push(`${request.method()} ${new URL(request.url()).pathname}`); });
  const shot = (name: string) => page.screenshot({ path: info.outputPath(`${name}.png`), fullPage: true });
  await signIn(page);
  await expect(page.getByRole('heading', { name: 'Your projects', exact: true })).toBeVisible();
  await expect(page.getByText('Loading study areas', { exact: true })).toHaveCount(0);
  await expect(page.locator('.project-card-list > button')).toHaveCount(6);
  expect(await page.locator('.project-connection').evaluate(el => getComputedStyle(el).maxHeight)).toBe('none');
  await shot('projects-default');
  await page.getByRole('button', { name: 'Synthetic projects', exact: true }).click();
  expect(await page.locator('.project-card .project-mode').allTextContents()).toEqual(Array(6).fill('SYNTHETIC'));
  const project = page.getByRole('combobox', { name: 'Project', exact: true });
  const originalProject = await project.inputValue();
  await page.getByRole('searchbox', { name: 'Search loaded projects' }).fill('no-matching-loaded-project-acceptance');
  await expect(page.getByText('No matching loaded projects', { exact: true })).toBeVisible();
  await expect(project).toHaveValue(originalProject);
  await shot('projects-no-match');
  await page.getByRole('searchbox', { name: 'Search loaded projects' }).clear();
  await page.getByRole('button', { name: 'All projects', exact: true }).click();
  for (let attempt = 0; !(await project.locator(`option[value="${realProject}"]`).count()); attempt++) {
    expect(attempt).toBeLessThan(15);
    await page.getByRole('button', { name: 'Load more projects', exact: true }).click();
    await expect(project).toBeEnabled();
  }
  await project.selectOption(realProject);
  const aoi = page.getByLabel('Selected AOI', { exact: true });
  await expect(aoi.locator(`option[value="${realAoi}"]`)).toHaveCount(1);
  await page.getByRole('button', { name: 'Real projects', exact: true }).click();
  await page.getByRole('searchbox', { name: 'Search loaded projects' }).fill('Al Reem');
  await page.getByRole('button', { name: 'Refresh workspace', exact: true }).click();
  await expect(project).toBeEnabled();
  await expect(project).toHaveValue(realProject);
  await expect(aoi.locator(`option[value="${realAoi}"]`)).toHaveCount(1);
  await shot('projects-real-study');
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations).toEqual([]);

  // Exercise local form validation without creating or altering retained data.
  await page.locator('.project-create > summary').click();
  await page.getByRole('button', { name: 'Create project', exact: true }).click();
  expect(await page.getByLabel('Project name', { exact: true }).evaluate(el => (el as HTMLInputElement).validity.valueMissing)).toBe(true);
  await shot('project-create-validation');
  await page.locator('.project-create > summary').click();
  await page.locator('.project-boundary-editor > summary').click();
  await expect(page.getByRole('region', { name: 'AOI map', exact: true })).toHaveAttribute('data-map-ready', 'true', { timeout: 30000 });
  await page.getByLabel('AOI name', { exact: true }).fill('Unsaved validation only');
  await page.getByLabel('AOI geometry (GeoJSON)').fill('invalid');
  await page.getByRole('button', { name: 'Save AOI', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('Geometry must be valid GeoJSON');
  await shot('boundary-validation');
  await page.getByRole('button', { name: 'New AOI', exact: true }).click();
  await page.locator('.project-boundary-editor > summary').click();
  // Refresh clears the validation notice and retains the actual authorized scope.
  await page.getByRole('button', { name: 'Refresh workspace', exact: true }).click();
  await expect(project).toBeEnabled();
  await aoi.selectOption(realAoi);
  await expect(page.locator('[data-study-ready=true]')).toBeVisible({ timeout: 30000 });
  await settleStudyMap(page);
  const canvas = await page.locator('.study-map-stage > .project-map canvas').elementHandle();
  for (const mode of ['Understand', 'Act', 'Impact', 'Data & Science', 'Explore']) {
    await page.getByRole('navigation', { name: 'Research modes' }).getByRole('button', { name: mode, exact: true }).click();
    await expect(page.getByRole('navigation', { name: 'Research modes' }).getByRole('button', { name: mode, exact: true })).toHaveAttribute('aria-pressed', 'true');
    await expect(aoi).toHaveValue(realAoi);
    expect(await canvas!.evaluate(el => el.isConnected)).toBe(true);
  }
  const collapse = page.getByRole('button', { name: 'Collapse inspector', exact: true });
  if (await collapse.isVisible()) await collapse.click();
  const map = page.locator('.study-map-stage > .project-map');
  const camera = await map.getAttribute('data-camera');
  await map.locator('canvas').click();
  await map.locator('canvas').press('+');
  await expect.poll(() => map.getAttribute('data-camera')).not.toBe(camera);
  await shot('real-workspace');
  await page.locator('.project-connection > summary').click();
  await page.getByRole('button', { name: 'Edit selected AOI', exact: true }).click();
  await expect(page.getByLabel('AOI name', { exact: true })).not.toHaveValue('');
  await shot('existing-boundary-editor');
  await page.getByRole('navigation', { name: 'Project navigation' }).getByRole('button', { name: 'Planning Studio' }).click();
  expect(await canvas!.evaluate(el => el.isConnected)).toBe(true);

  const realPreferences = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage).filter(([key]) => key.startsWith('therma:map:v3:'))));
  await page.getByRole('link', { name: 'Synthetic demo', exact: true }).click();
  await expect(page.getByText('SYNTHETIC DEMONSTRATION', { exact: true })).toBeVisible();
  await showStudyInspector(page);
  await page.getByLabel('Selected area (synthetic)').selectOption('park');
  await expect(page.getByTestId('metric-Surface temperature')).toHaveText('36.4°C');
  await shot('synthetic-demo');
  expect(await page.evaluate(() => Object.fromEntries(Object.entries(localStorage).filter(([key]) => key.startsWith('therma:map:v3:'))))).toEqual(realPreferences);
  await page.getByRole('link', { name: 'Project workspace', exact: true }).click();
  await expect(page.locator('[data-study-ready=true]')).toBeVisible({ timeout: 30000 });
  await expect(page.getByLabel('Selected AOI', { exact: true })).toHaveValue(realAoi);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(errors).toEqual([]); expect(failed).toEqual([]); expect(writes).toEqual([]);
  expect([...assets].some(asset => asset.includes('ProjectWorkspace-'))).toBe(true);
  writeFileSync(info.outputPath('production-assets-and-errors.json'), JSON.stringify({ assets: [...assets], errors, failed, writes }, null, 2));
  await info.attach('production-assets-and-errors', { body: JSON.stringify({ assets: [...assets], errors, failed, writes }), contentType: 'application/json' });
});

test('project and immutable boundary operations succeed in an isolated new SYNTHETIC project', async ({ page }, info) => {
  test.skip(!process.env.BASE_URL || info.project.name !== 'desktop', 'One production CRUD check; responsive forms are covered separately.');
  test.setTimeout(90000);
  const resumeName = process.env.THERMA_UI_CRUD_RESUME_NAME;
  const name = resumeName ?? `SYNTHETIC UI regression ${Date.now()}`;
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await signIn(page);
  if (resumeName) {
    const selection = page.getByRole('combobox', { name: 'Project', exact: true });
    for (let attempt = 0; !(await selection.locator('option').filter({ hasText: name }).count()); attempt++) {
      expect(attempt).toBeLessThan(15);
      await page.getByRole('button', { name: 'Load more projects', exact: true }).click();
      await expect(selection).toBeEnabled();
    }
    await selection.selectOption({ label: `${name} · SYNTHETIC` });
  } else {
    await page.locator('.project-create > summary').click();
    await page.getByLabel('Project name', { exact: true }).fill(name);
    await page.getByRole('combobox', { name: 'Project data mode', exact: true }).selectOption('SYNTHETIC');
    await page.getByRole('button', { name: 'Create project', exact: true }).click();
  }
  await expect(page.getByRole('heading', { name, exact: true })).toBeVisible();
  const projectId = await page.getByRole('combobox', { name: 'Project', exact: true }).inputValue();
  writeFileSync(info.outputPath('isolated-crud-checkpoint.json'), JSON.stringify({ projectId, name, stage: 'project-created' }, null, 2));
  expect(projectId).not.toBe(realProject);
  const mutations: string[] = [];
  page.on('request', request => {
    const path = new URL(request.url()).pathname;
    if (path.startsWith('/api/') && request.method() !== 'GET') mutations.push(`${request.method()} ${path}`);
  });
  await page.locator('.project-boundary-editor > summary').click();
  await page.getByLabel('AOI name', { exact: true }).fill('SYNTHETIC UI boundary');
  // Existing test geometry; no data acquisition, source publication or analysis.
  await page.getByLabel('AOI geometry (GeoJSON)').fill(JSON.stringify({ type: 'Polygon', coordinates: [[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.4]]] }));
  await page.getByRole('button', { name: 'Save AOI', exact: true }).click();
  await expect(page.getByText('Saved SYNTHETIC UI boundary, version 1.', { exact: true })).toBeVisible();
  const aoiId = await page.getByLabel('Selected AOI', { exact: true }).inputValue();
  expect(aoiId).not.toBe(realAoi);
  await expect(page.locator('[data-study-ready=true]')).toBeVisible({ timeout: 30000 });
  await page.locator('.project-connection > summary').click();
  await page.getByRole('button', { name: 'Edit selected AOI', exact: true }).click();
  await page.getByLabel('AOI name', { exact: true }).fill('SYNTHETIC UI boundary revised');
  await page.getByRole('button', { name: 'Save AOI', exact: true }).click();
  await expect(page.getByText('Saved SYNTHETIC UI boundary revised, version 2.', { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByLabel('Selected AOI', { exact: true })).toHaveValue(aoiId);
  await expect(page.locator('[data-study-ready=true]')).toBeVisible({ timeout: 30000 });
  await page.locator('.project-connection > summary').click();
  await expect(page.getByText('Selected AOI: SYNTHETIC UI boundary revised · version 2', { exact: true })).toBeVisible();
  await page.screenshot({ path: info.outputPath('synthetic-crud-version-2.png'), fullPage: true });
  await page.getByRole('button', { name: 'Archive selected AOI', exact: true }).click();
  await expect(page.getByText('AOI archived. Its geometry versions are retained.', { exact: true })).toBeVisible();
  await expect(page.getByLabel('Selected AOI', { exact: true })).toHaveValue('');
  await expect(page.getByText('No study boundaries', { exact: true })).toBeVisible();
  await page.screenshot({ path: info.outputPath('synthetic-crud-archived.png'), fullPage: true });
  expect(mutations).toHaveLength(3);
  expect(mutations.every(path => path.includes(`/projects/${projectId}/aois`))).toBe(true);
  expect(errors).toEqual([]);
  writeFileSync(info.outputPath('isolated-crud.json'), JSON.stringify({ projectId, aoiId, projectName: name, mode: 'SYNTHETIC', mutations, errors, result: 'PASS', retainedOriginalsChanged: false }, null, 2));
});

test('project loading, denied and empty states use the same management surface', async ({ page }, info) => {
  test.skip(!process.env.BASE_URL, 'Requires production identity.');
  test.setTimeout(60000);
  await signIn(page);
  let release!: () => void;
  const held = new Promise<void>(resolve => { release = resolve; });
  await page.route('**/api/v1/projects?*', async route => { await held; await route.continue(); });
  await page.getByRole('button', { name: 'Refresh workspace', exact: true }).click();
  await expect(page.getByText('Updating projects', { exact: true })).toBeVisible();
  await page.screenshot({ path: info.outputPath('projects-loading-controlled.png'), fullPage: true });
  release();
  await expect(page.getByRole('button', { name: 'Refresh workspace', exact: true })).toBeEnabled();
  await page.unroute('**/api/v1/projects?*');
  await page.route('**/api/v1/projects?*', route => route.fulfill({ status: 403, contentType: 'application/problem+json', body: JSON.stringify({ detail: 'Controlled acceptance: project access denied.' }) }));
  await page.getByRole('button', { name: 'Refresh workspace', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('project access denied');
  await page.screenshot({ path: info.outputPath('projects-denied-controlled.png'), fullPage: true });
  await page.unroute('**/api/v1/projects?*');
  await page.route('**/api/v1/projects?*', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ items: [], nextCursor: null }) }));
  await page.evaluate(() => sessionStorage.clear());
  await page.reload();
  await expect(page.getByText('No projects available', { exact: true })).toBeVisible();
  await expect(page.getByText('Choose a project', { exact: true }).last()).toBeVisible();
  await page.screenshot({ path: info.outputPath('projects-empty-controlled.png'), fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('accepted login styling and authentication remain functional', async ({ page }, info) => {
  test.skip(!process.env.BASE_URL, 'Requires production identity.');
  await page.goto('/?workspace=projects');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.locator('#username')).toBeVisible();
  await expect(page.locator('#kc-login')).toHaveCSS('background-color', 'rgb(20, 111, 104)');
  await page.screenshot({ path: info.outputPath('login.png'), fullPage: true });
  await page.getByRole('button', { name: 'Show password' }).click();
  await expect(page.locator('#password')).toHaveAttribute('type', 'text');
  await page.getByRole('button', { name: 'Hide password' }).click();
  await expect(page.locator('#password')).toHaveAttribute('type', 'password');
  await page.locator('#username').fill('planner');
  await page.locator('#password').fill('local-planner-only');
  await page.locator('#kc-login').click();
  await expect(page.getByRole('button', { name: 'Sign out', exact: true })).toBeVisible({ timeout: 30000 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
