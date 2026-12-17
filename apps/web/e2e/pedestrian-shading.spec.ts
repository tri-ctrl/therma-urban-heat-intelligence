import { expect, test } from '@playwright/test';
import { openStudy, showStudyInspector, showStudyLayers, settleStudyMap } from './helpers/study';
import type { Readable } from 'openapi-typescript-helpers';
import type { components } from '../src/api/generated';

type Result = Readable<components['schemas']['ShadowResult']>;
test('retained pedestrian shading in the production Concept B workspace', async ({ page }) => {
  test.skip(!process.env.THERMA_REAL_PEDESTRIAN_UI, 'Requires the authorized retained REAL catalogue.');
  test.setTimeout(120000);
  page.setDefaultTimeout(15000);
  const errors: string[] = [];
  const apiErrors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('response', response => {
    const path = new URL(response.url()).pathname;
    if (response.status() >= 400 && path.startsWith('/api/')) apiErrors.push(`${response.status()} ${path}`);
  });
  await openStudy(page);
  await showStudyInspector(page);
  const workspace = page.locator('.study-workspace');
  const map = page.locator('.study-map-stage > .project-map');
  await expect(map).toHaveAttribute('data-map-ready', 'true');
  const canvas = map.locator('canvas');
  const mountedCanvas = await canvas.elementHandle();
  const panel = page.getByRole('region', { name:'Pedestrian shading', exact:true });
  const mode = page.getByRole('navigation', { name:'Research modes' });
  await showStudyLayers(page);
  await page.getByRole('combobox', { name:'Population source', exact:true }).selectOption('');
  await mode.getByRole('button', { name:'Understand', exact:true }).click();
  const request = (matches: (body: components['schemas']['ShadowQuery']) => boolean = () => true) =>
    page.waitForResponse(r => r.url().endsWith('/gis/shadows') && matches(r.request().postDataJSON()));
  async function read(response: Awaited<ReturnType<typeof request>>): Promise<Result> {
    expect(response.status(), await response.text().then(s => s.slice(0, 255))).toBe(200);
    return response.json();
  }
  const initial = request();
  await page.getByRole('combobox', { name:'Understand analysis', exact:true }).selectOption('pedestrian');
  let result = await read(await initial);
  const date = panel.getByLabel('Simulation date', { exact:true });
  if (await date.inputValue() !== '2026-12-16') {
    const updated = request(body => body.date === '2026-12-16');
    await date.fill('2026-12-16');
    result = await read(await updated);
  }
  expect(result.pedestrian?.modelledShadedLengthM).toBeGreaterThan(0);
  const observation = await page.locator('.study-dates button[aria-pressed=true]').textContent();
  const capture = async (name: string, heading: string) => {
    await panel.getByRole('heading', { name:heading, exact:true }).scrollIntoViewIfNeeded();
    await settleStudyMap(page);
    await workspace.screenshot({ path:test.info().outputPath(name + '.png') });
  };

  await showStudyLayers(page);
  const layers = page.getByRole('complementary', { name:'Layer manager' });
  await layers.getByRole('combobox', { name:'Layer group', exact:true }).selectOption('Pedestrian shading');
  for (const name of ['Mapped pedestrian infrastructure', 'Modelled shaded segments', 'Remaining unresolved segments']) {
    await expect(layers.getByRole('checkbox', { name, exact:true })).toBeChecked();
  }
  await capture('01-pedestrian-workspace', 'Pedestrian shading');
  await capture('03-geographic-summary', 'Geographic pedestrian summary');

  const firstPage = result.pedestrian!.infrastructureLayer.features.slice(0, 12);
  const segment = firstPage.find(f => f.geometry.type === 'LineString' && f.properties.mappedLengthM > 15)!;
  const table = panel.locator('details.gis-table');
  await table.locator(':scope > summary').click();
  const row = table.getByRole('button', { name:segment.properties.sourceId, exact:true });
  await row.click();
  const inspection = panel.getByRole('region', { name:'Pedestrian segment inspection' });
  await expect(inspection).toContainText(segment.properties.sourceId);
  await expect(row).toHaveAttribute('aria-pressed', 'true');
  await settleStudyMap(page);
  await page.getByRole('button', { name:'Clear selection', exact:true }).click();
  const coordinates = segment.geometry.coordinates as number[][];
  const [a,b] = coordinates;
  const [lon,lat] = [(a[0]+b[0])/2,(a[1]+b[1])/2];
  const camera = JSON.parse((await map.getAttribute('data-camera'))!);
  const size = (await canvas.boundingBox())!;
  const mercY = (value: number) => (1 - Math.asinh(Math.tan(value * Math.PI / 180)) / Math.PI) / 2;
  const scale = 512 * 2 ** camera.zoom;
  const position = { x: size.width/2+(lon-camera.center[0])*scale/360, y: size.height/2+(mercY(lat)-mercY(camera.center[1]))*scale };
  await canvas.hover({ position });
  await expect(canvas).toHaveAttribute('title', /Mapped pedestrian segment/);
  await canvas.click({ position });
  await expect(inspection).toContainText(segment.properties.sourceId);
  await expect(row).toHaveAttribute('aria-pressed', 'true');
  await table.locator(':scope > summary').click();
  await capture('02-segment-inspection', 'Pedestrian segment inspection');

  const comparison = request(body => body.comparePedestrian === true);
  await panel.getByRole('button', { name:'Compare morning, midday and afternoon' }).click();
  const samples = (await read(await comparison)).pedestrian?.comparison;
  expect(samples?.map(x => x.localTime)).toEqual(['09:00', '12:00', '15:00']);
  expect(new Set(samples?.map(x => x.modelledShadedLengthM)).size).toBe(3);
  await capture('04-time-comparison', 'Pedestrian time comparison');
  const exports = page.locator('details').filter({ has:page.getByText('Research map & evidence exports', { exact:true }) });
  await exports.locator(':scope > summary').click();
  await expect(exports.getByRole('button', { name:'Download attributed map PNG' })).toBeDisabled();
  await exports.locator(':scope > summary').click();

  const featureTable = page.locator('details').filter({ has:page.getByText('Browse features · accessible map alternative', { exact:true }) });
  await featureTable.locator(':scope > summary').click();
  await featureTable.getByRole('combobox', { name:'Table facility category', exact:true }).selectOption('SCHOOL');
  await featureTable.locator('.study-feature-list button').first().click();
  await panel.getByRole('combobox', { name:'Pedestrian analysis area', exact:true }).selectOption('object');
  const originalBuffer = request(body => !!body.objectId);
  await panel.getByRole('button', { name:'Use selected facility' }).click();
  await read(await originalBuffer);
  const buffer = request(body => body.bufferMeters === 300);
  await panel.getByRole('combobox', { name:'Pedestrian facility buffer', exact:true }).selectOption('300');
  const facility = await read(await buffer);
  expect(facility.pedestrianFacility?.categories).toContain('SCHOOL');
  await panel.getByRole('button', { name:'Fit facility buffer support' }).click();
  await capture('05-facility-context', 'Facility pedestrian context');
  await capture('06-partial-support', 'Coverage and methodology');
  expect(await page.locator('.study-dates button[aria-pressed=true]').textContent()).toBe(observation);
  await mode.getByRole('button', { name:'Explore', exact:true }).click();
  await expect(panel).toHaveCount(0);
  expect(await mountedCanvas!.evaluate(element => element.isConnected)).toBe(true);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(errors).toEqual([]);
  expect(apiErrors).toEqual([]);
});
