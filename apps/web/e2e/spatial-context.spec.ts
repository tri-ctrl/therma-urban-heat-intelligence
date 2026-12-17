import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
test('retained research context preserves selection, limitations, metric buffers and backend release gates',async({page})=>{
  test.skip(!process.env.THERMA_REAL_CONTEXT_UI,'Requires retained approved local context inputs.');
  test.setTimeout(120_000);
  await page.goto('/?workspace=projects');
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await page.locator('#username').fill('planner');await page.locator('#password').fill('local-planner-only');await page.locator('#kc-login').click();
  await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible({timeout:20_000});
  const project=page.getByRole('combobox',{name:'Project',exact:true});await expect(project).toBeEnabled({timeout:20_000});
  const id='1bdc93b0-c696-5843-8a44-a30d7af9987b';
  while(await project.locator(`option[value="${id}"]`).count()===0) await page.getByRole('button',{name:'Load more projects'}).click();
  await project.selectOption(id);await page.getByLabel('Selected AOI',{exact:true}).selectOption('e7f78f70-39ff-5d76-bdaa-a7a4ca14ceaf');
  const region=page.getByRole('region',{name:'Research spatial context',exact:true});
  await expect(region).toContainText('distinct mapped objects',{timeout:30_000});
  await expect(region).toContainText('OSM completeness UNKNOWN');
  await expect(region).toContainText('Independent validation NOT_PERFORMED');
  await region.getByLabel('Context buffer').selectOption('500');
  await expect(region.getByRole('table')).toContainText('ROAD');
  await region.getByText('Context evidence and limitations',{exact:true}).click();
  await expect(region.getByLabel('Context provenance')).toContainText('NOT_ESTABLISHED');
  await expect(region.getByLabel('Context provenance')).toContainText('historicalAlignment');
  const selected=await region.getByLabel('Context hotspot').inputValue();
  for(const title of ['Who is affected?','What can we change?','What if we intervene?','Where should we invest first?','Did the intervention work?']) {
    await page.getByRole('button',{name:new RegExp(title.replace('?','\\?'))}).click();
    await expect(region.getByLabel('Context buffer')).toHaveValue('500');
    await expect(region.getByLabel('Context hotspot')).toHaveValue(selected);
  }
  expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze()).violations).toEqual([]);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
  await region.screenshot({path:`test-results/context-${test.info().project.name}.png`});
  await page.route('**/api/v1/spatial-context**',route=>route.fulfill({status:503,contentType:'application/problem+json',body:'{"detail":"Context unavailable for test"}'}));
  await region.getByLabel('Context buffer').selectOption('300');
  await expect(region.getByRole('alert')).toContainText('Context unavailable for test');
  await expect(region.getByRole('button',{name:'Refresh spatial context'})).toBeEnabled();
});
