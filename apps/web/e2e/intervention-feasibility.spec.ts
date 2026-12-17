import { expect, test, type Response } from '@playwright/test';
import { readFileSync, writeFileSync } from 'node:fs';
import { openStudy, settleStudyMap, showStudyInspector, showStudyLayers } from './helpers/study';
import type { components } from '../src/api/generated';

type Geometry = components['schemas']['Geometry'];
type Screening = components['schemas']['InterventionScreening'];
type Saved = components['schemas']['InterventionScenarioVersion'];

test('creates, screens and versions candidates in the production Act workspace', async ({ page }) => {
  const evidence = process.env.THERMA_IF_EVIDENCE;
  test.skip(!evidence, 'Requires the authorized retained REAL study and read-only API probes.');
  test.setTimeout(150000);
  page.setDefaultTimeout(15000);
  const probes = JSON.parse(readFileSync(evidence!+'/retained-probes.json','utf8')) as {
    building: Extract<Geometry,{type:'Polygon'}>; boundary: Geometry; segment: string
  };
  const errors: string[] = [];
  const apiErrors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('response', response => {
    const path = new URL(response.url()).pathname;
    if (response.status() >= 400 && path.startsWith('/api/')) apiErrors.push(`${response.status()} ${path}`);
  });
  await openStudy(page);
  await showStudyInspector(page);
  await showStudyLayers(page);
  const workspace = page.locator('.study-workspace');
  const map = page.locator('.study-map-stage > .project-map');
  const canvas = map.locator('canvas');
  await expect(map).toHaveAttribute('data-map-ready','true');
  const mounted = await canvas.elementHandle();
  const mode = page.getByRole('navigation',{ name:'Research modes' });
  await mode.getByRole('button',{ name:'Act',exact:true }).click();
  const panel = page.getByRole('region',{ name:'Intervention feasibility',exact:true });
  const editor = panel.getByRole('textbox',{ name:'Proposal geometry (GeoJSON)' });
  const capture = async (file: string, locator: ReturnType<typeof page.locator>) => {
    await locator.evaluate(element => element.scrollIntoView({block:'start',inline:'nearest'}));
    await settleStudyMap(page);
    await workspace.screenshot({ path:test.info().outputPath(file+'.png') });
  };
  const receive = (path: string, method = 'POST') => page.waitForResponse(r =>
    new URL(r.url()).pathname === '/api/v1'+path && r.request().method() === method);
  async function json<T>(response: Promise<Response>, expected = 200): Promise<T> {
    const result = await response;
    const body = await result.text();
    expect(result.status(),body.slice(0,400)).toBe(expected);
    return JSON.parse(body);
  }

  const layers = page.getByRole('complementary',{ name:'Layer manager' });
  const catalogue = layers.getByRole('combobox',{ name:'Urban catalogue' });
  const catalogueId = await catalogue.inputValue();
  const population = layers.getByRole('combobox',{ name:'Population source' });
  await expect(population.locator('option')).toHaveCount(2,{ timeout:30000 });
  await population.selectOption({ index:1 });
  for (const name of ['LST raster','Hotspot components']) {
    const item = layers.getByRole('checkbox',{ name,exact:true });
    if (await item.isChecked()) await item.uncheck();
  }
  await layers.getByRole('combobox',{name:'Map facility category',exact:true}).selectOption('BUILDING');
  // Fit the map to a retained building probe, then use the existing drawing controls and actual map clicks.
  await editor.fill(JSON.stringify(probes.building));
  await panel.getByRole('button',{ name:'Fit candidate footprint' }).click();
  await settleStudyMap(page);
  await panel.getByRole('button',{ name:'Draw proposal polygon' }).click();
  const camera = JSON.parse((await map.getAttribute('data-camera'))!);
  const rect = (await canvas.boundingBox())!;
  const mercY = (latitude: number) => (1 - Math.asinh(Math.tan(latitude * Math.PI / 180)) / Math.PI) / 2;
  const scale = 512 * 2 ** camera.zoom;
  for (const [lon,lat] of probes.building.coordinates[0].slice(0,4)) {
    await canvas.click({ position:{ x:rect.width/2+(lon-camera.center[0])*scale/360,
      y:rect.height/2+(mercY(lat)-mercY(camera.center[1]))*scale } });
  }
  await expect(panel.getByRole('status').filter({hasText:'Proposal vertices: 4'})).toBeVisible();
  await panel.getByRole('button',{ name:'Close proposal polygon' }).click();
  await capture('01-candidate-creation',panel.getByRole('heading',{ name:'Intervention Canvas',exact:true }));

  const screenRequest = receive('/scenarios/screening');
  await panel.getByRole('button',{ name:'Screen spatial constraints' }).click();
  const screened = await json<Screening>(screenRequest);
  expect(screened.coveredByStudy).toBe(true);
  const results = panel.getByRole('region',{name:'Constraint screening results'});
  const building = results.getByRole('button',{name:'Highlight Mapped building footprints',exact:true});
  await expect(building).toContainText('Conflict detected');
  await building.click();
  await expect(building).toHaveAttribute('aria-pressed','true');
  await layers.getByRole('combobox',{name:'Layer group'}).selectOption('Study');
  const overlay = layers.getByRole('checkbox',{ name:'Candidate constraints',exact:true });
  await expect(overlay).toBeChecked();
  await overlay.uncheck(); await overlay.check();
  await capture('02-constraint-screening',results.getByRole('heading',{name:'Constraint screening results'}));

  // Use an actual retained line through the shared feature table.
  await panel.getByText('Use a mapped pedestrian segment',{exact:true}).click();
  await panel.getByRole('button',{ name:'Browse mapped pedestrian segments' }).click();
  const table = page.locator('details.gis-table').filter({ has:page.getByText('Browse features · accessible map alternative',{exact:true}) });
  await expect(table).toHaveAttribute('open','');
  await table.getByRole('searchbox').fill('osm:way:1013442661');
  await table.locator('.study-feature-list button').filter({ hasText:'osm:way:1013442661' }).click();
  await expect(page.getByRole('region',{name:'Authoritative feature inspector'})).toContainText(probes.segment);
  await panel.getByLabel('Assumed full width (m)',{exact:true}).fill('4');
  const seedRequest = receive('/scenarios/screening');
  await panel.getByRole('button',{name:'Replace footprint from selected segment'}).click();
  const seed = await json<Screening>(seedRequest);
  expect(seed.origin?.segmentId).toBe(probes.segment);
  await capture('03-pedestrian-origin',panel.getByText(/Pedestrian origin/));

  const vegetation = receive('/gis/vegetation'), morphology = receive('/gis/morphology'), residents = receive('/population/summaries');
  await results.getByText('Candidate planning context',{exact:true}).click();
  await Promise.all([json(vegetation),json(morphology),json(residents)]);
  const context = page.getByRole('region',{name:'Candidate planning context',exact:true});
  await expect(context).toContainText('Observed LST');
  await expect(context).toContainText('Observed NDVI');
  await expect(context).toContainText('Mapped building morphology');
  await expect(context).toContainText('Estimated residential population · WorldPop 2020');
  await capture('04-planning-context',context.getByRole('heading',{name:'Candidate planning context'}));
  await context.getByLabel('Baseline date').fill('2026-12-16');
  const shadeRequest = receive('/gis/shadows');
  await context.getByRole('button',{name:'Load modelled baseline shade'}).click();
  await json(shadeRequest);
  await expect(context).toContainText('sunlight conditions unknown on unresolved lengths');
  await capture('05-selected-time-baseline',context.getByRole('group',{name:'Existing pedestrian shading · selected time'}));

  const recorded = process.env.THERMA_IF_REUSE_VERSIONS ? JSON.parse(readFileSync(evidence!+'/saved-versions.json','utf8')) as [string,string] : null;
  const save = panel.getByRole('button',{name:'Save proposal version',exact:true});
  let second: Saved;
  if (recorded) {
    // Presentation-only recheck uses the already-verified immutable browser versions.
    await page.getByText('Saved proposal geometries',{exact:true}).click();
    const metadata = JSON.parse(readFileSync(evidence!+'/saved-version-metadata.json','utf8')) as Pick<Saved,'id'|'scenarioId'|'definition'>;
    second = metadata as Saved;
  } else {
    const create = receive('/scenarios');
    await save.click();
    const first = await json<Saved>(create,201);
    await expect(panel).toContainText('Saved proposal v1');
    const edited = structuredClone(seed.proposalGeometry);
    if (edited.type !== 'Polygon') throw new Error('Expected editable polygon');
    const [x,y] = edited.coordinates[0][0];
    edited.coordinates = edited.coordinates.map(ring => ring.map(([lon,lat]) => [x+(lon-x)*.98,y+(lat-y)*.98]));
    await editor.fill(JSON.stringify(edited));
    const update = receive('/scenarios');
    await save.click();
    second = await json<Saved>(update,201);
    expect(second.predecessorVersionId).toBe(first.id);
    writeFileSync(evidence!+'/saved-versions.json', JSON.stringify([first.id,second.id])+'\n');
    writeFileSync(evidence!+'/saved-version-metadata.json', JSON.stringify({id:second.id,scenarioId:second.scenarioId,definition:second.definition})+'\n');
    await expect(panel).toContainText('Saved proposal v2');
    await page.getByText('Saved proposal geometries',{exact:true}).click();
  }
  const savedButton = page.getByRole('button',{name:new RegExp('Proposal '+second.scenarioId.slice(0,8)+' · v2')});
  await expect(page.getByRole('button',{ name:'Next proposal page',exact:true })).toBeVisible();
  if (!(await savedButton.count())) {
    const nextPage = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/scenarios' && r.request().method() === 'GET');
    await page.getByRole('button',{name:'Next proposal page',exact:true}).click();
    await json(nextPage);
  }
  await savedButton.click();
  await expect(panel).toContainText('Saved proposal v2');
  await expect.poll(async () => JSON.parse(await editor.inputValue())).toEqual(second.definition.proposalGeometry);
  await capture('06-proposal-persistence',panel.getByText(/Saved proposal v2/));

  await page.getByText('Research map & evidence exports',{exact:true}).click();
  await expect(page.getByRole('button',{name:'Download attributed map PNG',exact:true})).toBeDisabled();
  await expect(page.getByRole('button',{name:'Prepare printable research view',exact:true})).toBeDisabled();
  await page.getByRole('button',{name:'Start another candidate',exact:true}).click();
  await catalogue.selectOption('');
  await panel.getByLabel('Intervention type').selectOption('TREE_PLANTING');
  await editor.fill(JSON.stringify(probes.boundary));
  await panel.getByRole('button',{name:'Fit candidate footprint'}).click();
  const missing = receive('/scenarios/screening');
  await panel.getByRole('button',{name:'Screen spatial constraints'}).click();
  const partial = await json<Screening>(missing);
  expect(partial.aoiCoverageFraction).toBeGreaterThan(0);
  expect(partial.aoiCoverageFraction).toBeLessThan(1);
  await expect(results).toContainText('Insufficient evidence');
  await expect(results).toContainText('No retained map inventory selected');
  await capture('07-missing-evidence',results.getByRole('heading',{name:'Constraint screening results'}));
  await catalogue.selectOption(catalogueId);
  expect(await mounted!.evaluate(element => element.isConnected)).toBe(true);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(errors).toEqual([]);
  expect(apiErrors).toEqual([]);
});
