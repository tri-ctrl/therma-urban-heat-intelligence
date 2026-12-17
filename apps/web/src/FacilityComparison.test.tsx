/** SYNTHETIC component fixtures; no scientific or real-data validation. */
import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { StudyProvider, useStudy, addFacilitySelection } from './StudyContext';
import { FacilityComparisonPanel, sortFacilities, useFacilityComparison } from './FacilityComparison';
import { ResearchExports } from './ResearchExports';
vi.mock('./identity', () => ({ identity: { subject: 'SYNTHETIC-member' }, accessToken: async () => 'SYNTHETIC-token' }));
const headers = { 'Content-Type': 'application/json' };
const geometry = { type: 'Point', coordinates: [54.41, 24.49] };
const metric = { mean: 0, minimum: 0, maximum: 0, validAreaM2: 100, validCoverageFraction: 1, status: 'AVAILABLE', unit: 'unitless', nullReason: null };
const item = { facility: { id: 'SYNTHETIC-1', source_id: 'SYNTHETIC source', name: null, categories: ['SCHOOL'], geometry, marker: geometry }, status: 'PARTIAL', nullReason: 'PARTIAL_AUTHORIZED_AOI_SUPPORT', requestedAreaM2: 200, supportedAreaM2: 100, aoiCoverageFraction: .5, bufferMeters: 100, requestedGeometry: geometry, supportedGeometry: geometry, lst: { ...metric, mean: null, nullReason: 'NO_VALID_PUBLISHED_CELL_SUPPORT', status: 'UNAVAILABLE' }, ndvi: metric, population: { estimatedPopulationOnValidSupport: 0, residentialPopulationProxy: null, densityPerKm2ValidSupport: 0, validAreaM2: 100, validCoverageFraction: 1, status: 'PARTIAL', nullReason: 'PARTIAL_AUTHORIZED_AOI_SUPPORT' } };
const comparison = { items: [item], overlaps: [{ firstId: 'SYNTHETIC-1', secondId: 'SYNTHETIC-2', requestedOverlapAreaM2: 5, supportedOverlapAreaM2: 2 }], sources: {}, parameters: {}, limitations: ['SYNTHETIC only'], areaCrs: 'EPSG:6933', bufferCrs: 'EPSG:32640' };
const fetcher = vi.fn(async (request: Request) => new Response(JSON.stringify(request.url.includes('/study/snapshot') ? { thermal: [], vegetation: [], hotspots: [], catalogues: [{ runId: 'SYNTHETIC-catalogue' }] } : request.url.includes('/gis/features') ? { items: [{ id: 'SYNTHETIC-1', source_id: 'SYNTHETIC source', categories: ['SCHOOL'], tags: { name: 'SYNTHETIC School' }, geometry }], nextCursor: null } : comparison), { headers }));
beforeEach(() => { sessionStorage.clear();localStorage.clear();fetcher.mockClear();vi.stubGlobal('fetch', fetcher); });
afterEach(() => vi.unstubAllGlobals());
function Consumer({ exports = false }: { exports?: boolean }) {
  const study = useStudy();const state = useFacilityComparison(true, null);
  return <><output aria-label="Selection count">{study.facilities.length}</output><button onClick={() => study.addFacility({ runId: study.selection.catalogue, id: 'SYNTHETIC-1' })}>Select fixture</button><button onClick={() => study.setBuffer(500)}>Change radius</button><button onClick={() => study.select({ catalogue: 'SYNTHETIC-other' })}>Other catalogue</button><FacilityComparisonPanel map={null} dataset={null} choice={null} choose={() => {}} category="" onCategory={() => {}} state={state} />{exports && <ResearchExports map={{} as never} populationRunId="SYNTHETIC-pop" comparisonRestricted layers={[]} basemap="offline-light" feature={null} />}</>;
}
it('bounds distinct selection to five without persisting facility references', async () => {
  let refs: { id: string; runId: string }[] = [];
  for (let i = 0; i < 6; i++) refs = addFacilitySelection(refs, { id: String(i), runId: 'SYNTHETIC' });
  expect(refs).toHaveLength(5);expect(addFacilitySelection(refs, refs[0])).toBe(refs);
  render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer /></StudyProvider>);
  await screen.findByText('SYNTHETIC School');await userEvent.click(screen.getByText('Select fixture'));await userEvent.click(screen.getByText('Select fixture'));
  expect(screen.getByLabelText('Selection count')).toHaveTextContent('1');expect(JSON.stringify(localStorage)).not.toContain('SYNTHETIC-1');
  await userEvent.click(screen.getByText('Other catalogue'));expect(screen.getByLabelText('Selection count')).toHaveTextContent('0');
});
it('reuses discovery search/category/area controls and scoped server pagination', async () => {
  render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer /></StudyProvider>);
  await screen.findByText('SYNTHETIC School');await userEvent.type(screen.getByLabelText('Facility name or source search'), 'School');
  await waitFor(() => expect(fetcher.mock.calls.some(([r]) => r.url.includes('search=School') && r.url.includes('withinStudy=true'))).toBe(true));
  expect(screen.getByLabelText('Table facility category')).toBeVisible();expect(screen.getByLabelText('Facility geographic area')).toBeVisible();
  await userEvent.click(screen.getByRole('button', { name: 'Add SYNTHETIC source to comparison' }));
  expect(await screen.findByRole('button', { name: 'Remove SYNTHETIC source from comparison' })).toBeVisible();
});
it('shows zero separately from unavailable values, partial support and overlap without totals', async () => {
  render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer /></StudyProvider>);
  await screen.findByText('SYNTHETIC School');await userEvent.click(screen.getByText('Select fixture'));
  const table = await screen.findByRole('table');expect(within(table).getAllByText('0').length).toBeGreaterThan(0);
  expect(within(table).getByText(/NO_VALID_PUBLISHED_CELL_SUPPORT/)).toBeVisible();expect(screen.getByText('Partial or unavailable comparison support')).toBeVisible();
  expect(screen.getByText('Overlapping facility buffers')).toBeVisible();expect(screen.getByText(/Do not sum population/)).toBeVisible();
  const request = fetcher.mock.calls.map(([r]) => r).find(r => r.url.endsWith('/facilities/comparisons'))!;
  expect(await request.clone().json()).toMatchObject({ bufferMeters: 100, facilityIds: ['SYNTHETIC-1'], catalogueRunId: 'SYNTHETIC-catalogue', purpose: 'RESEARCH', populationRunId: null });
});
it('aborts obsolete comparisons and never paints their late responses', async () => {
  let obsolete: Request | undefined;let resolve: ((r: Response) => void) | undefined;
  const normal = fetcher.getMockImplementation()!;
  fetcher.mockImplementation(async r => { if (r.url.endsWith('/facilities/comparisons') && !obsolete) { obsolete = r;return new Promise<Response>(done => { resolve = done; }); }return normal(r); });
  render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer /></StudyProvider>);
  await screen.findByText('SYNTHETIC School');await userEvent.click(screen.getByText('Select fixture'));await waitFor(() => expect(obsolete).toBeDefined());
  await userEvent.click(screen.getByText('Change radius'));await screen.findByRole('table');expect(obsolete!.signal.aborted).toBe(true);
  await act(async () => resolve!(new Response(JSON.stringify({ ...comparison, items: [{ ...item, facility: { ...item.facility, name: 'SYNTHETIC STALE' } }] }), { headers })));
  expect(screen.queryByText('SYNTHETIC STALE')).toBeNull();fetcher.mockImplementation(normal);
});
it('clears selection on authorized study change and keeps restricted captures disabled without population layers', async () => {
  const view = render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer exports /></StudyProvider>);
  await screen.findByText('SYNTHETIC School');await userEvent.click(screen.getByText('Select fixture'));await screen.findByRole('table');
  view.rerender(<StudyProvider projectId="SYNTHETIC-other-project" aoiVersionId="SYNTHETIC-other-aoi"><Consumer exports /></StudyProvider>);
  expect(screen.getByLabelText('Selection count')).toHaveTextContent('0');
  expect(screen.getByRole('button', { name: 'Download attributed map PNG', hidden: true })).toBeDisabled();expect(screen.getByRole('button', { name: 'Prepare printable research view', hidden: true })).toBeDisabled();
});
it('sorts supported values descriptively with zero preserved and missing last in both directions', () => {
  const rows = [item, { ...item, facility: { ...item.facility, id: 'SYNTHETIC-high' }, ndvi: { ...metric, mean: .8 } }, { ...item, facility: { ...item.facility, id: 'SYNTHETIC-missing' }, ndvi: { ...metric, mean: null } }];
  expect(sortFacilities(rows as never, 'ndvi', false).map(i => i.facility.id)).toEqual(['SYNTHETIC-1', 'SYNTHETIC-high', 'SYNTHETIC-missing']);
  expect(sortFacilities(rows as never, 'ndvi', true).map(i => i.facility.id)).toEqual(['SYNTHETIC-high', 'SYNTHETIC-1', 'SYNTHETIC-missing']);
});
