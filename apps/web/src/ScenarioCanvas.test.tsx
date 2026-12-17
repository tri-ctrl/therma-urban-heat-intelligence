import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { components } from './api/generated';
import { useState } from 'react';
import { StudyProvider } from './StudyContext';
import { ScenarioCanvas } from './ScenarioCanvas';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token', identity: { subject: 'SYNTHETIC-member' } }));
vi.mock('./WorkspaceMap', () => ({ WorkspaceMap: () => <p>SYNTHETIC map fixture; coordinate editor available</p> }));
afterEach(() => vi.unstubAllGlobals());
const selection = { projectId: 'SYNTHETIC', aoiVersionId: 'fixture', hotspotRunId: 'hotspot', catalogueRunId: 'objects',
  componentId: 'a'.repeat(64), lstRunId: 'thermal', vegetationRunId: 'optical', bufferMeters: 100 };
const missing = { value: null, nullReason: 'SYNTHETIC_INPUT_UNAVAILABLE' };
const candidate: components['schemas']['ScreeningCandidate'] = { id: 'SYNTHETIC', ruleId: 'PATH_CANOPY', action: 'TREE_CANOPY',
  title: 'SYNTHETIC canopy proposal', rationale: 'Fixture', status: 'REQUIRES_CHECKS', evidenceClass: 'ASSOCIATED',
  sourceObject: { id: 'SYNTHETIC-object', sourceId: 'SYNTHETIC-source', categories: ['PEDESTRIAN_PATH'], geometry: { type: 'Point', coordinates: [54.4, 24.4] }, clippedAreaM2: 0, clippedLengthM: 0 },
  requiredChecks: [], assumptions: [], additionalChecks: [], feasibility: missing, waterAssumption: { ...missing, unit: 'litre/day' }, maintenanceAssumption: missing, temperatureReduction: missing };
const polygon = { type: 'Polygon', coordinates: [[[54.4, 24.4], [54.401, 24.4], [54.401, 24.401], [54.4, 24.4]]] };
const product = { state: 'EXPLORATORY', reviewStatus: 'PENDING', independentValidation: 'NOT_PERFORMED', limitations: ['Weather NOT_ESTABLISHED'], provenance: [] };
function response(data: unknown, status = 200) { return new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } }); }
it('draws accessible coordinates, saves null assumptions and requires an explicit run; edits invalidate execution', async () => {
  const requests: { url: string; body: unknown }[] = [];
  vi.stubGlobal('fetch', vi.fn(async (r: Request) => {
    const body = r.method === 'POST' && !r.url.includes('simulate') ? await r.json() : null;
    requests.push({ url: r.url, body });
    return response(r.url.includes('simulate') ? { shadow: missing, temperatureReduction: missing, missingInputs: ['VERIFIED_BASELINE_HEIGHT_DSM_GEOMETRY'], product,
      solarPosition: null, solarNullReason: 'SCENARIO_TIME_UNAVAILABLE', shadeHours: missing, requiredSources: ['SYNTHETIC required DSM source'] }
      : { id: 'SYNTHETIC-version', version: 1, proposalAreaM2: 5600, status: 'PROPOSAL_ONLY', product }, 200);
  }));
  render(<ScenarioCanvas selection={selection} candidate={candidate} />);
  expect(requests).toHaveLength(0); expect(screen.getByRole('button', { name: 'Save proposal version' })).toBeDisabled();
  expect(screen.getByRole('button', { name: 'Run scenario screening' })).toBeDisabled();
  await userEvent.click(screen.getByRole('button', { name: 'Draw proposal polygon' }));
  for (const [longitude, latitude] of [[54.4, 24.4], [54.401, 24.4], [54.401, 24.401]]) {
    await userEvent.clear(screen.getByLabelText('Proposal longitude')); await userEvent.type(screen.getByLabelText('Proposal longitude'), String(longitude));
    await userEvent.clear(screen.getByLabelText('Proposal latitude')); await userEvent.type(screen.getByLabelText('Proposal latitude'), String(latitude));
    await userEvent.click(screen.getByRole('button', { name: 'Add proposal vertex' }));
  }
  await userEvent.click(screen.getByRole('button', { name: 'Close proposal polygon' }));
  expect(JSON.parse((screen.getByLabelText('Proposal geometry (GeoJSON)') as HTMLTextAreaElement).value)).toEqual(polygon);
  expect(requests).toHaveLength(0);
  await userEvent.click(screen.getByRole('button', { name: 'Save proposal version' }));
  await screen.findByText(/Saved proposal v1/); expect(requests).toHaveLength(1);
  const request = requests[0].body as { parameters: Record<string, unknown> };
  expect(Object.values(request.parameters).every(v => v === null)).toBe(true);
  await userEvent.click(screen.getByRole('button', { name: 'Run scenario screening' }));
  expect(await screen.findByText(/Scenario execution unavailable/)).toBeVisible(); expect(requests).toHaveLength(2);
  expect(screen.getByText('Solar position unavailable: SCENARIO_TIME_UNAVAILABLE.')).toBeVisible();
  await userEvent.type(screen.getByLabelText('Assumed mature height (m)'), '8');
  expect(screen.queryByText(/Scenario execution unavailable/)).toBeNull();
  expect(screen.getByRole('button', { name: 'Run scenario screening' })).toBeDisabled();
});
it('shows modelled solar geometry with assumed time while keeping shadows and thermal response unavailable', async () => {
  vi.stubGlobal('fetch', vi.fn(async (r: Request) => response(r.url.includes('simulate')
    ? { shadow: missing, temperatureReduction: missing, missingInputs: ['VERIFIED_BASELINE_HEIGHT_DSM_GEOMETRY'], product,
      solarPosition: { timeUtc: '2003-10-17T19:30:30Z', elevationDegrees: 39.872046, azimuthDegrees: 194.340241, status: 'AVAILABLE' },
      solarNullReason: null, shadeHours: missing, requiredSources: [] }
    : { id: 'SYNTHETIC-version', version: 1, proposalAreaM2: 5600, status: 'PROPOSAL_ONLY', product })));
  render(<ScenarioCanvas selection={selection} candidate={{ ...candidate, sourceObject: { ...candidate.sourceObject, geometry: polygon as components['schemas']['Geometry'] } }} />);
  await userEvent.type(screen.getByLabelText('Scenario time (ISO with UTC or offset)'), '2003-10-17T19:30:30Z');
  await userEvent.click(screen.getByRole('button', { name: 'Save proposal version' })); await screen.findByText(/Saved proposal v1/);
  await userEvent.click(screen.getByRole('button', { name: 'Run scenario screening' }));
  expect(await screen.findByText(/MODELLED geometric solar position/)).toHaveTextContent('elevation 39.87° · azimuth 194.34°');
  expect(screen.getByText(/Shade hours unavailable/)).toBeVisible();
  expect(screen.getByText(/Temperature reduction unavailable/)).toBeVisible();
});
it('shows spatial rejection without losing the proposal and permits a corrected retry', async () => {
  let fail = true;
  vi.stubGlobal('fetch', vi.fn(async () => fail ? response({ detail: 'Proposal must be within the exact approved AOI' }, 422)
    : response({ id: 'SYNTHETIC-version', version: 1, proposalAreaM2: 5600, status: 'PROPOSAL_ONLY', product })));
  render(<ScenarioCanvas selection={selection} candidate={{ ...candidate, sourceObject: { ...candidate.sourceObject, geometry: polygon as components['schemas']['Geometry'] } }} />);
  await userEvent.click(screen.getByRole('button', { name: 'Save proposal version' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('within the exact approved AOI');
  expect(screen.getByRole('button', { name: 'Run scenario screening' })).toBeDisabled();
  fail = false; await userEvent.click(screen.getByRole('button', { name: 'Save proposal version' }));
  expect(await screen.findByText(/Saved proposal v1/)).toBeVisible();
});
it('compares only a saved version, displays null costs and invalidates comparison after edits', async () => {
  vi.stubGlobal('fetch', vi.fn(async (r: Request) => response(r.url.includes('comparison')
    ? { metricCrs:'EPSG:32640', geometry:{baselineAreaM2:5600,proposalAreaM2:5600,overlapAreaM2:5600,unionAreaM2:5600,addedFootprintM2:0},
      cost:{value:null,nullReason:'COMPLETE_QUANTITY_UNIT_PRICE_DATE_SOURCE_REQUIRED',missingInputs:['COSTSOURCE_UNAVAILABLE'],limitation:'SYNTHETIC cost fixture'},
      shadeBenefit:missing,temperatureReduction:missing,product }
    : { id:'SYNTHETIC-version',version:1,proposalAreaM2:5600,status:'PROPOSAL_ONLY',product })));
  render(<ScenarioCanvas selection={selection} candidate={{ ...candidate, sourceObject:{ ...candidate.sourceObject, geometry:polygon as components['schemas']['Geometry'] } }} />);
  expect(screen.getByRole('button',{name:'Compare saved proposal'})).toBeDisabled();
  await userEvent.click(screen.getByRole('button',{name:'Save proposal version'}));await screen.findByText(/Saved proposal v1/);
  await userEvent.click(screen.getByRole('button',{name:'Compare saved proposal'}));
  expect(await screen.findByRole('region',{name:'Scenario comparison'})).toHaveTextContent('Cost unavailable');
  expect(screen.getByRole('row',{name:'Union 5600.0'})).toBeVisible();
  await userEvent.type(screen.getByLabelText('Assumed cost quantity'),'3');
  expect(screen.queryByRole('region',{name:'Scenario comparison'})).toBeNull();
  expect(screen.getByRole('button',{name:'Compare saved proposal'})).toBeDisabled();
});

it('retains unsaved geometry and assumptions across panel unmount only within the same study', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => response({ thermal: [], vegetation: [], hotspots: [], catalogues: [] })));
  function Panels() {
    const [open, setOpen] = useState(true);
    return <><button onClick={() => setOpen(v => !v)}>Toggle fixture inspector</button>{open && <ScenarioCanvas selection={selection} candidate={candidate} />}</>;
  }
  const view = render(<StudyProvider projectId={selection.projectId} aoiVersionId={selection.aoiVersionId}><Panels /></StudyProvider>);
  await userEvent.clear(screen.getByLabelText('Proposal geometry (GeoJSON)'));
  await userEvent.type(screen.getByLabelText('Proposal geometry (GeoJSON)'), 'retained SYNTHETIC invalid draft');
  await userEvent.type(screen.getByLabelText('Assumed mature height (m)'), '8');
  await userEvent.click(screen.getByRole('button', { name: 'Toggle fixture inspector' }));
  await userEvent.click(screen.getByRole('button', { name: 'Toggle fixture inspector' }));
  expect(screen.getByLabelText('Proposal geometry (GeoJSON)')).toHaveValue('retained SYNTHETIC invalid draft');
  expect(screen.getByLabelText('Assumed mature height (m)')).toHaveValue(8);
  expect(screen.getByRole('button', { name: 'Save proposal version' })).toBeDisabled();
  view.unmount();
  render(<StudyProvider projectId="SYNTHETIC-other-project" aoiVersionId={selection.aoiVersionId}><Panels /></StudyProvider>);
  expect(screen.getByLabelText('Proposal geometry (GeoJSON)')).not.toHaveValue('retained SYNTHETIC invalid draft');
  expect(screen.getByLabelText('Assumed mature height (m)')).toHaveValue(null);
});
