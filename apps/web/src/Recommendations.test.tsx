import { afterEach, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Recommendations } from './Recommendations';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token' }));
afterEach(() => vi.unstubAllGlobals());
const props = { projectId: 'SYNTHETIC', aoiVersionId: 'fixture', hotspotRunId: 'hotspot', catalogueRunId: 'objects',
  componentId: 'a'.repeat(64), lstRunId: 'thermal', vegetationRunId: 'optical', bufferMeters: 100 };
function fixture(component = props.componentId) {
  return { componentId: component, candidates: [{ id: 'SYNTHETIC-candidate', ruleId: 'PATH_CANOPY', action: 'TREE_CANOPY', title: 'Screen path canopy',
    sourceObject: { id: 'SYNTHETIC-object', sourceId: 'SYNTHETIC-path', geometry: { type: 'LineString', coordinates: [[54.4, 24.4], [54.401, 24.4]] }, clippedAreaM2: 0, clippedLengthM: 12 }, rationale: 'Mapped path intersects context',
    feasibility: { value: null, nullReason: 'REQUIRED_SITE_CONSTRAINTS_UNASSESSED' }, waterAssumption: { value: null, nullReason: 'WATER_UNAVAILABLE' },
    maintenanceAssumption: { value: null, nullReason: 'MAINTENANCE_UNAVAILABLE' }, temperatureReduction: { value: null, nullReason: 'UNCALIBRATED_TEMPERATURE_DELTAS_DISABLED' },
    requiredChecks: [{ id: 'HEIGHT', value: null, nullReason: 'SUITABLE_HEIGHT_GEOMETRY_UNAVAILABLE', requiredSource: 'Surveyed geometry' }], additionalChecks: ['Site permission'], assumptions: ['Mature crown unknown'] }],
    nextCursor: 'SYNTHETIC-next', sourceProfile: { context: { coverage: { withinRetainedAOIFraction: .6 } } },
    ruleSet: { configuration: { version: '1.0.0', rules: [{ id: 'PATH_CANOPY', title: 'Screen path canopy' }] }, sha256: 'a'.repeat(64) },
    limitations: ['No cooling established'], product: { limitations: ['Weather NOT_ESTABLISHED'] } };
}
function response(data: unknown, status = 200) { return new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } }); }
it('shows object-specific evidence, real zero area and missing feasibility/water/maintenance without fabricated cooling', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => response(fixture())));
  render(<Recommendations {...props} />);
  const card = await screen.findByRole('article');
  expect(card).toHaveTextContent('SYNTHETIC-path'); expect(card).toHaveTextContent('clipped area 0.0 m²');
  expect(card).toHaveTextContent('Feasibility unavailable: REQUIRED_SITE_CONSTRAINTS_UNASSESSED');
  await userEvent.click(within(card).getByText('Required checks and assumptions'));
  expect(card).toHaveTextContent('HEIGHT: UNKNOWN'); expect(card).toHaveTextContent('WATER_UNAVAILABLE');
  expect(card).toHaveTextContent('MAINTENANCE_UNAVAILABLE'); expect(card).toHaveTextContent('UNCALIBRATED_TEMPERATURE_DELTAS_DISABLED');
  await userEvent.click(screen.getByText('Screening evidence and limitations'));
  expect(screen.getByLabelText('Candidate screening evidence')).toHaveTextContent('"value": null');
});
it('filters versioned rules and pages explicitly, preserving no-match availability', async () => {
  const fetcher = vi.fn(async (req: Request) => {
    const q = new URL(req.url).searchParams;
    return response(q.get('cursor') ? { ...fixture(), candidates: [], nextCursor: null } : fixture());
  });
  vi.stubGlobal('fetch', fetcher); render(<Recommendations {...props} />);
  await screen.findByRole('article'); await userEvent.selectOptions(screen.getByLabelText('Screening rule'), 'PATH_CANOPY');
  await screen.findByRole('article');
  expect(new URL(fetcher.mock.calls.at(-1)![0].url).searchParams.get('ruleIds')).toBe('PATH_CANOPY');
  await userEvent.click(screen.getByRole('button', { name: 'Next candidate page' }));
  expect(await screen.findByText(/No mapped candidate matches/)).toHaveTextContent('Missing OSM records do not establish absence');
  expect(screen.getByRole('button', { name: 'Next candidate page' })).toBeDisabled();
});
it('clears stale candidates on scope change and supports error/retry', async () => {
  let fail = false;
  vi.stubGlobal('fetch', vi.fn(async (req: Request) => fail ? response({ detail: 'Screening unavailable for test' }, 503) : response(fixture(req.url.includes('/bbbb') ? 'b'.repeat(64) : props.componentId))));
  const { rerender } = render(<Recommendations {...props} />); await screen.findByRole('article');
  fail = true; rerender(<Recommendations {...props} componentId={'b'.repeat(64)} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Screening unavailable for test');
  expect(screen.queryByRole('article')).toBeNull();
  fail = false; await userEvent.click(screen.getByRole('button', { name: 'Refresh candidate screening' }));
  expect(await screen.findByText(/Component bbbbbbbbbbbb/)).toBeVisible();
});
