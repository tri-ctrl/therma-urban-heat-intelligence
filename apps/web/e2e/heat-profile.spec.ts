import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
test('selected real hotspot profile keeps source dates, missing canopy, context and evidence across questions',async({page})=>{
  test.skip(!process.env.THERMA_REAL_PROFILE_UI,'Requires retained real publications.');test.setTimeout(120_000);
  await page.goto('/?workspace=projects');await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await page.locator('#username').fill('planner');await page.locator('#password').fill('local-planner-only');await page.locator('#kc-login').click();
  await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible({timeout:20_000});
  const project=page.getByRole('combobox',{name:'Project',exact:true});await expect(project).toBeEnabled({timeout:20_000});
  const id='1bdc93b0-c696-5843-8a44-a30d7af9987b';while(await project.locator(`option[value="${id}"]`).count()===0) await page.getByRole('button',{name:'Load more projects'}).click();
  await project.selectOption(id);await page.getByLabel('Selected AOI',{exact:true}).selectOption('e7f78f70-39ff-5d76-bdaa-a7a4ca14ceaf');
  const profile=page.getByRole('region',{name:'Selected hotspot profile',exact:true});
  await expect(profile).toContainText('source 2023-09-24T06:46:36.654178Z',{timeout:30_000});
  await expect(profile).toContainText('source 2023-09-30T07:02:46.869000Z');
  await expect(profile).toContainText('SUITABLE_CANOPY_DATA_UNAVAILABLE');await expect(profile).toContainText('paired inference disabled');
  const selector=page.getByLabel('Context hotspot');const first=await selector.inputValue();const second=await selector.locator('option').nth(1).getAttribute('value');
  await selector.selectOption(second!);await expect(profile).toContainText(second!.slice(0,12));
  await profile.getByText('Profile evidence and limitations',{exact:true}).click();
  await expect(profile.getByLabel('Hotspot profile evidence')).toContainText('NOT_ESTABLISHED');
  await expect(profile.getByLabel('Hotspot profile evidence')).toContainText('EXPLORATORY');
  for(const title of ['Who is affected?','What can we change?','What if we intervene?','Where should we invest first?','Did the intervention work?']) {
    await page.getByRole('button',{name:new RegExp(title.replace('?','\\?'))}).click();await expect(selector).toHaveValue(second!);
    await expect(profile).toContainText(second!.slice(0,12));
  }
  expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze()).violations).toEqual([]);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
  await profile.screenshot({path:`test-results/profile-${test.info().project.name}.png`});
  await page.route('**/api/v1/heat-profiles**',route=>route.fulfill({status:503,contentType:'application/problem+json',body:'{"detail":"Profile unavailable for test"}'}));
  await selector.selectOption(first);await expect(profile.getByRole('alert')).toContainText('Profile unavailable for test');
  await expect(profile.getByRole('button',{name:'Refresh hotspot profile'})).toBeEnabled();
});
