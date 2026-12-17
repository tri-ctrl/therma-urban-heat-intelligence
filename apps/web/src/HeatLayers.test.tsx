import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HeatLayers } from './HeatLayers';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-unit-token' }));
afterEach(() => vi.unstubAllGlobals());
const fixture = { runId: '50000000-0000-4000-8000-000000000001', sourceRunId: '50000000-0000-4000-8000-000000000002', aoiVersionId: '50000000-0000-4000-8000-000000000003', dataMode: 'REAL', reviewStatus: 'PENDING', legend: { minimum: 20, maximum: 65, unit: 'degree_Celsius', palette: [] }, evidencePath: '/runs/fixture/manifest', summary: { measurement: 'LAND_SURFACE_TEMPERATURE', unit: 'degree_Celsius', gridMeters: 100, validCells: 1, aoiCells: 2, acceptedGridAreaFraction: .5, sourceAcquiredAt: '2023-09-24T06:00:00Z', sourceAcquiredAtDubai: '2023-09-24T10:00:00+04:00', minimumSurfaceTemperatureC: -4.5, maximumSurfaceTemperatureC: -4.5, limitations: ['SYNTHETIC unit fixture only'] } };
it('keeps exact negative and missing values in the map alternative and exposes QA toggles', async () => {
  const fetcher = vi.fn(async (request: Request) => new Response(JSON.stringify(new URL(request.url).pathname.endsWith('/layers') ? { items: [fixture] } : { items: [
    { ordinal: 1, cell_id: 'E100N100', value: -4.5, null_reason: null, valid_fraction: .9 },
    { ordinal: 2, cell_id: 'E200N100', value: null, null_reason: 'NO_VALID_LAND_OBSERVATION', valid_fraction: 0 },
  ], nextCursor: null }), { headers: { 'Content-Type': 'application/json' } }));
  vi.stubGlobal('fetch', fetcher); const select = vi.fn(); const user = userEvent.setup();
  render(<HeatLayers projectId="fixture-project" aoiVersionId={fixture.aoiVersionId} onLayer={select} />);
  await screen.findByText(/1 accepted of 2 AOI cells/);
  await user.click(screen.getByText('Accessible LST cell table'));
  expect(await screen.findByRole('table')).toHaveTextContent('-4.500');
  expect(screen.getByRole('table')).toHaveTextContent('Unavailable');
  expect(screen.getByRole('table')).toHaveTextContent('NO_VALID_LAND_OBSERVATION');
  await user.click(screen.getByLabelText('100 m QA cell outlines'));
  expect(select).toHaveBeenLastCalledWith(expect.objectContaining({ vector: true, runId: fixture.runId }));
  expect(screen.getByText(/Independent scientific validation NOT_PERFORMED/)).toBeVisible();
});
it('reports a failed layer request with a retry control and no substitute values', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: 'Tiles unavailable' }), { status: 503, headers: { 'Content-Type': 'application/problem+json' } })));
  render(<HeatLayers projectId="fixture-project" aoiVersionId={fixture.aoiVersionId} onLayer={vi.fn()} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Tiles unavailable');
  expect(screen.getByRole('button', { name: 'Refresh map layers' })).toBeEnabled();
  expect(screen.queryByRole('table')).not.toBeInTheDocument();
});
