import { expect, test } from '@playwright/test';
import { openStudy, showStudyInspector, settleStudyMap } from './helpers/study';

test.use({ actionTimeout: 10000 });
test('proposal drawing stays active with the inspector collapsed and saves an immutable polygon', async ({ page }) => {
  test.skip(!process.env.THERMA_REAL_GIS_UI, 'Retained authorized real study required.');
  test.setTimeout(90000);
  await openStudy(page); await showStudyInspector(page);
  await page.getByText('Saved proposal geometries', { exact: true }).click();
  await page.getByRole('button', { name: /^Proposal / }).first().click();
  const editor = page.getByRole('region', { name: 'Intervention Canvas', exact: true });
  await expect(editor).toBeVisible();
  await editor.getByRole('button', { name: 'Draw proposal polygon', exact: true }).click();
  await page.getByRole('button', { name: 'Collapse inspector', exact: true }).click();
  await settleStudyMap(page);
  const canvas = page.locator('.study-map-stage > .project-map canvas');
  const box = (await canvas.boundingBox())!;
  for (const [x, y] of [[.475, .475], [.525, .475], [.5, .525]]) {
    await canvas.click({ position: { x: box.width * x, y: box.height * y } });
  }
  await showStudyInspector(page);
  await expect(editor.getByRole('status').filter({ hasText: 'Proposal vertices: 3' })).toBeVisible();
  await editor.getByRole('button', { name: 'Close proposal polygon', exact: true }).click();
  const geometry = JSON.parse(await editor.getByRole('textbox', { name: 'Proposal geometry (GeoJSON)', exact: true }).inputValue());
  expect(geometry.coordinates[0]).toHaveLength(4);
  const loadedGeometry = page.waitForResponse(r => r.request().method() === 'GET' && /\/api\/v1\/scenarios\/[0-9a-f-]+(?:\?|$)/.test(r.url()) && r.status() === 200);
  await editor.getByRole('button', { name: 'Save proposal version', exact: true }).click();
  await expect(editor).toContainText('Saved proposal v', { timeout: 30000 });
  await (await loadedGeometry).json();
  await page.getByRole('button', { name: 'Collapse inspector', exact: true }).click();
  await settleStudyMap(page);
  await page.locator('.study-workspace').screenshot({ path: test.info().outputPath('drawn-proposal.png') });
});
