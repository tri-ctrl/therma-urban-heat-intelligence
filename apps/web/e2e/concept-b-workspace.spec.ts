import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { openStudy } from './helpers/study';

test('Concept B preserves the real study, camera and feature across responsive panel and question navigation', async ({ page }, info) => {
  test.skip(!process.env.THERMA_REAL_GIS_UI, 'Requires retained approved REAL publications.');
  test.setTimeout(120000);
  const errors: string[] = []; page.on('pageerror', error => errors.push(error.message));
  await openStudy(page);
  const workspace = page.locator('.study-workspace');
  const map = page.getByRole('region', { name: 'AOI map', exact: true });
  const canvas = map.locator('canvas');
  const panels = page.getByRole('navigation', { name: 'Workspace panels' });
  const layersButton = panels.getByRole('button', { name: 'Layers', exact: true });
  const inspectorButton = panels.getByRole('button', { name: 'Inspector', exact: true });
  const layers = page.getByRole('complementary', { name: 'Layer manager' });
  const inspector = page.getByRole('complementary', { name: 'Feature inspector' });
  const compact = page.viewportSize()!.width <= 1100;
  const shot = async (name: string) => page.screenshot({ path: info.outputPath(`${name}.png`), fullPage: true });
  const openLayers = async () => {
    if (!(await layers.isVisible())) await layersButton.click();
    const sources = layers.locator('.study-sources');
    if (!(await sources.evaluate(element => (element as HTMLDetailsElement).open))) await sources.locator('summary').click();
  };
  const openInspector = async () => { if (!(await inspector.isVisible())) await inspectorButton.click(); };
  await expect(map).toHaveAttribute('data-map-ready', 'true', { timeout: 20000 });
  await expect(map).toHaveAttribute('data-map-idle', 'true', { timeout: 20000 });
  await expect(workspace).toContainText('URBAN PLANNING STUDIO');
  if (compact) { await expect(layers).toBeHidden(); await expect(inspector).toBeHidden(); }
  const stage = await page.locator('.study-map-stage').boundingBox();
  expect(stage!.width).toBeGreaterThan(page.viewportSize()!.width * .5);
  expect(stage!.height).toBeGreaterThan(page.viewportSize()!.height * .5);
  const timeline = await page.getByRole('region', { name: 'Acquisition timeline' }).boundingBox();
  expect(timeline!.y + timeline!.height).toBeLessThanOrEqual(page.viewportSize()!.height + 1);
  await shot('studio-default');
  await canvas.evaluate(element => element.setAttribute('data-map-instance', 'retained'));
  await openLayers();
  const thermal = page.getByRole('combobox', { name: 'Thermal observation', exact: true });
  await thermal.selectOption({ label: '2023-09-24T06:46:36.654178Z' });
  const source = await thermal.inputValue();
  await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
  await expect(map).toHaveAttribute('data-map-idle', 'true', { timeout: 20000 });
  if (!compact) {
    const separator = page.getByRole('separator', { name: 'Resize layer panel' });
    const before = (await layers.boundingBox())!.width;
    await separator.focus(); await page.keyboard.press('ArrowRight');
    expect((await layers.boundingBox())!.width).toBe(before + 16);
    const box = (await separator.boundingBox())!;
    await page.mouse.move(box.x + box.width / 2, box.y + 80); await page.mouse.down();
    await page.mouse.move(box.x + box.width / 2 + 30, box.y + 80); await page.mouse.up();
    expect((await layers.boundingBox())!.width).toBe(before + 46);
    const right = page.getByRole('separator', { name: 'Resize inspector panel' });
    const rightBefore = (await inspector.boundingBox())!.width;
    await right.focus(); await page.keyboard.press('ArrowLeft');
    expect((await inspector.boundingBox())!.width).toBe(rightBefore + 16);
    await shot('studio-resized');
  } else {
    await expect(inspector).toBeHidden();
    await shot('studio-layers');
    await page.getByRole('button', { name: 'Collapse layers', exact: true }).click();
    await expect(layersButton).toBeFocused();
  }
  if (await layers.isVisible()) await page.getByRole('button', { name: 'Collapse layers', exact: true }).click();
  await openInspector();
  await page.getByRole('button', { name: /^Hotspot 1/ }).click();
  const authoritative = page.getByRole('region', { name: 'Authoritative feature inspector' });
  await expect(authoritative).toContainText('40000', { timeout: 20000 });
  const featureId = await authoritative.locator('dd').first().innerText();
  const profile = page.getByRole('region', { name: 'Selected hotspot profile', exact: true });
  await expect(profile).toContainText('2023-09-24T06:46:36.654178Z', { timeout: 30000 });
  await expect(profile).toContainText('SUITABLE_CANOPY_DATA_UNAVAILABLE');
  const camera = await map.getAttribute('data-camera');
  for (const question of ['Who is affected?', 'What can we change?', 'What if we intervene?', 'Where should we invest first?', 'Did the intervention work?', 'Why is it hot?']) {
    await page.getByRole('navigation', { name: 'Six intelligence questions' }).getByRole('button', { name: question, exact: true }).click();
    await expect(canvas).toHaveAttribute('data-map-instance', 'retained');
    await expect(authoritative).toContainText(featureId);
    await expect(map).toHaveAttribute('data-camera', camera!);
  }
  for (const mode of ['Data & Science', 'Explore', 'Understand']) {
    await page.getByRole('navigation', { name: 'Research modes' }).getByRole('button', { name: mode, exact: true }).click();
    await expect(canvas).toHaveAttribute('data-map-instance', 'retained');
    await expect(authoritative).toContainText(featureId);
    await expect(map).toHaveAttribute('data-camera', camera!);
  }
  await shot('studio-selected-feature');
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations).toEqual([]);
  if (compact) { await page.getByRole('button', { name: 'Collapse inspector', exact: true }).focus(); await page.keyboard.press('Escape'); await expect(inspectorButton).toBeFocused(); }
  else await page.getByRole('button', { name: 'Collapse inspector', exact: true }).click();
  await openLayers(); await expect(thermal).toHaveValue(source);
  await thermal.selectOption('');
  await page.getByRole('button', { name: 'Collapse layers', exact: true }).click();
  await expect(page.locator('.study-map-caption')).toContainText('No thermal source selected');
  await shot('studio-missing-source');
  await openLayers(); await thermal.selectOption(source); await page.getByRole('button', { name: 'Collapse layers', exact: true }).click();
  // Exercise the real canvas after overlay/layout changes; resizing must not break map gestures.
  const box = (await canvas.boundingBox())!;
  const beforePan = await map.getAttribute('data-camera');
  await page.mouse.move(box.x + box.width * .6, box.y + box.height * .45); await page.mouse.down();
  await page.mouse.move(box.x + box.width * .6 + 45, box.y + box.height * .45 + 20, { steps: 8 }); await page.mouse.up();
  await expect(map).not.toHaveAttribute('data-camera', beforePan!, { timeout: 10000 });
  await expect(canvas).toHaveAttribute('data-map-instance', 'retained');
  if (!compact) {
    const cameraBeforeResize = await map.getAttribute('data-camera');
    const desktopSize = page.viewportSize()!;
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(layers).toBeHidden(); await expect(inspector).toBeHidden();
    await layersButton.click(); await expect(layers).toBeVisible();
    await page.setViewportSize(desktopSize);
    await expect(layers).toBeHidden(); await expect(inspector).toBeHidden();
    await expect(canvas).toHaveAttribute('data-map-instance', 'retained');
    await expect(map).toHaveAttribute('data-camera', cameraBeforeResize!);
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(errors).toEqual([]);
});
