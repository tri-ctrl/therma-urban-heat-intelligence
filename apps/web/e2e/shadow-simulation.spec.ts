import { expect, test, type Page } from '@playwright/test';
import { openStudy, showStudyLayers, showStudyInspector, settleStudyMap } from './helpers/study';
test.setTimeout(210000);

test('partial building shadows use the production Concept B map and independent simulation clock', async ({ page }) => {
 test.skip(!process.env.THERMA_REAL_SHADOW_UI,'Requires retained authorized REAL building catalogue.');page.setDefaultTimeout(20000);
 const errors:string[]=[],httpErrors:string[]=[];let recoveries=0;
 page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400&&new URL(r.url()).pathname.startsWith('/api/'))httpErrors.push(`${r.status()} ${new URL(r.url()).pathname}`);});
 await openStudy(page);await showStudyInspector(page);const workspace=page.locator('.study-workspace'),map=page.locator('.study-map-stage > .project-map');await expect(map).toHaveAttribute('data-map-ready','true');const canvas=await map.locator('canvas').elementHandle();
 await page.getByRole('navigation',{name:'Research modes'}).getByRole('button',{name:'Understand',exact:true}).click();
 const response=page.waitForResponse(r=>r.url().endsWith('/gis/shadows'));await page.getByRole('combobox',{name:'Understand analysis',exact:true}).selectOption('shadows');let first=await response;
 const panel=page.getByRole('region',{name:'Shadow simulation',exact:true});
 if(first.status()===503){await expect(panel).toContainText('Project storage unavailable');const retry=page.waitForResponse(r=>r.url().endsWith('/gis/shadows'));await panel.getByRole('button',{name:'Retry shadow simulation',exact:true}).click();first=await retry;recoveries++;}
 expect(first.status()).toBe(200);const initial=await first.json();expect(initial.eligibleObjectCount).toBe(72);expect(initial.unknownHeightCount).toBe(114);expect(initial.excludedObjectCount).toBe(121);
 await expect(panel.getByRole('heading',{name:'Geographic shadow summary',exact:true})).toBeVisible();
 if(await panel.getByLabel('Simulation date',{exact:true}).inputValue()!=='2026-12-16'){const date=page.waitForResponse(r=>r.url().endsWith('/gis/shadows')&&r.request().postDataJSON().date==='2026-12-16');await panel.getByLabel('Simulation date',{exact:true}).fill('2026-12-16');expect((await date).status()).toBe(200);}
 await showStudyLayers(page);const layers=page.getByRole('complementary',{name:'Layer manager'});await layers.getByRole('combobox',{name:'Layer group',exact:true}).selectOption('Shadow simulation');
 await expect(layers.getByRole('checkbox',{name:'Modelled building shadows',exact:true})).toBeChecked();await expect(layers.getByRole('checkbox',{name:'Unknown-height shadow context',exact:true})).toBeChecked();
 const shadowControls=layers.locator('li').filter({has:page.getByRole('checkbox',{name:'Modelled building shadows',exact:true})}).locator('details').first();await shadowControls.locator(':scope > summary').click();await layers.getByLabel('Modelled building shadows opacity',{exact:true}).focus();await layers.getByLabel('Modelled building shadows opacity',{exact:true}).press('ArrowLeft');await expect(layers.getByLabel('Modelled building shadows opacity',{exact:true})).toHaveValue('0.6');
 const inventory=panel.locator('.gis-table');await inventory.locator(':scope > summary').click();await inventory.getByRole('button',{name:'Inspect shadow building osm:way:168554211',exact:true}).click();await inventory.locator(':scope > summary').click();await settleStudyMap(page);
 await map.getByRole('button',{name:'Zoom out',exact:true}).click();await map.getByRole('button',{name:'Zoom out',exact:true}).click();await settleStudyMap(page);
 const inspector=page.getByRole('region',{name:'Authoritative feature inspector',exact:true});await expect(inspector).toContainText('292 m above local ground');
 async function simulate(minutes:number) {
  const changed=page.waitForResponse(r=>r.url().endsWith('/gis/shadows')&&r.request().postDataJSON().localTime===`${String(Math.floor(minutes/60)).padStart(2,'0')}:${String(minutes%60).padStart(2,'0')}`);
  await panel.getByRole('slider',{name:'Simulation local time',exact:true}).evaluate((element,value)=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(element,String(value));element.dispatchEvent(new Event('input',{bubbles:true}));element.dispatchEvent(new Event('change',{bubbles:true}));},minutes);
  const response=await changed;expect(response.status()).toBe(200);const data=await response.json();await expect(panel.getByRole('heading',{name:'Solar position',exact:true})).toBeVisible();await settleStudyMap(page);return data;
 }
 const observation=await page.locator('.study-dates button[aria-pressed=true]').textContent();
 const morning=await simulate(540);await panel.getByRole('heading',{name:'Shadow simulation',exact:true}).scrollIntoViewIfNeeded();await workspace.screenshot({path:test.info().outputPath('01-morning-simulation.png')});
 const midday=await simulate(720);await workspace.screenshot({path:test.info().outputPath('02-midday-simulation.png')});
 const afternoon=await simulate(900);await workspace.screenshot({path:test.info().outputPath('03-afternoon-simulation.png')});expect(morning.solar.azimuthDegrees).toBeLessThan(midday.solar.azimuthDegrees);expect(midday.solar.azimuthDegrees).toBeLessThan(afternoon.solar.azimuthDegrees);
 const toolbar=page.getByRole('toolbar',{name:'Map interaction tools'});await toolbar.getByRole('button',{name:'3D',exact:true}).click();await settleStudyMap(page);expect(JSON.parse((await map.getAttribute('data-camera'))!).pitch).toBe(50);await workspace.screenshot({path:test.info().outputPath('04-3d-projected-shadows.png')});
 await panel.getByRole('heading',{name:'Geographic shadow summary',exact:true}).scrollIntoViewIfNeeded();await workspace.screenshot({path:test.info().outputPath('05-geographic-shadow-summary.png')});
 await panel.getByRole('heading',{name:'Missing heights & partial support',exact:true}).scrollIntoViewIfNeeded();await expect(panel.getByRole('region',{name:'Shadow support and limitations',exact:true})).toContainText('114 polygon heights unknown');await workspace.screenshot({path:test.info().outputPath('06-missing-height-partial-support.png')});
 expect(await page.locator('.study-dates button[aria-pressed=true]').textContent()).toBe(observation);
 // The selected building receiver uses the same full caster inventory, then clips.
 const object=page.waitForResponse(r=>r.url().endsWith('/gis/shadows')&&r.status()===200);await panel.getByRole('combobox',{name:'Shadow analysis area',exact:true}).selectOption('object');expect((await(await object).json()).eligibleObjectCount).toBe(72);
 const buffer=page.waitForResponse(r=>r.url().endsWith('/gis/shadows')&&r.status()===200);await panel.getByRole('combobox',{name:'Shadow context buffer',exact:true}).selectOption('300');expect((await(await buffer).json()).parameters.bufferMeters).toBe(300);
 await panel.getByRole('button',{name:'Play shadow time',exact:true}).click();await expect(panel.getByRole('button',{name:'Pause shadow playback',exact:true})).toBeVisible();
 await page.getByRole('navigation',{name:'Research modes'}).getByRole('button',{name:'Explore',exact:true}).click();await expect(page.locator('.shadow-map-label')).toHaveCount(0);
 expect(await canvas!.evaluate(e=>e.isConnected)).toBe(true);expect(errors).toEqual([]);expect(httpErrors.filter(e=>e!=='503 /api/v1/gis/shadows')).toEqual([]);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 await test.info().attach('runtime-checks.json',{body:JSON.stringify({errors,httpErrors,storageRecoveries:recoveries,eligible:initial.eligibleObjectCount,unknown:initial.unknownHeightCount,simulationTimes:[morning.simulation,midday.simulation,afternoon.simulation]},null,2),contentType:'application/json'});
});
