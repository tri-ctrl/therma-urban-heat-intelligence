import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HotspotLayers } from './HotspotLayers';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token' }));
afterEach(() => vi.unstubAllGlobals());
it('retains zero, negative and missing values with exploratory scientific limitations', async () => {
  vi.stubGlobal('fetch', vi.fn(async (request: Request) => new Response(JSON.stringify(new URL(request.url).pathname.endsWith('/layers') ? { items: [{ runId: 'fixture', summary: { uniqueObservations: 5, cellsWithPersistence: 2, aoiCells: 3, validPersistenceAreaFraction: .7, componentCount: 0, componentCells: 0, scenes: [], referenceDefinition: 'Fixed reference' } }] } : { items: [
    { ordinal: 1, cell_id: 'E100N100', valid_dates: 5, valid_observations: 5, median_anomaly_k: -4, persistence: 0, null_reason: null, interval95: [0, 0] },
    { ordinal: 2, cell_id: 'E200N100', valid_dates: 0, valid_observations: 0, median_anomaly_k: null, persistence: null, null_reason: 'INSUFFICIENT_COMPARABLE_OBSERVATIONS', interval95: null }], nextCursor: null }), { headers: { 'Content-Type': 'application/json' } })));
  render(<HotspotLayers projectId="SYNTHETIC" aoiVersionId="aoi" />);
  expect(await screen.findByText(/Weather comparability NOT_ESTABLISHED/)).toBeVisible();
  await userEvent.click(screen.getByText('Accessible persistence cell table'));
  expect(await screen.findByRole('table')).toHaveTextContent('-4.00');
  expect(screen.getByRole('table')).toHaveTextContent('0.00');
  expect(screen.getByRole('table')).toHaveTextContent('Unavailable');
  expect(screen.getByRole('table')).toHaveTextContent('INSUFFICIENT_COMPARABLE_OBSERVATIONS');
});
it('reports service failure and offers retry without showing previews', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: 'Persistence unavailable' }), { status: 503, headers: { 'Content-Type': 'application/problem+json' } })));
  render(<HotspotLayers projectId="SYNTHETIC" aoiVersionId="aoi" />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Persistence unavailable');
  expect(screen.getByRole('button', { name: 'Refresh persistence evidence' })).toBeEnabled();
  expect(screen.queryByRole('table')).not.toBeInTheDocument();
});
