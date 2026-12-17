import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { VegetationLayers } from './VegetationLayers';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-unit-token' }));
afterEach(() => vi.unstubAllGlobals());
const fixture = { runId: 'fixture-run', aoiVersionId: 'fixture-aoi', summary: { sourceAcquiredAt: '2023-09-30T07:00:00Z', sourceAcquiredAtDubai: '2023-09-30T11:00:00+04:00', acceptedCells: 1, aoiCells: 2, acceptedGridAreaFraction: .5, landCover: { sourceVintage: 2021, acceptedCells: 1, validClassifiedAreaFraction: .6, classLabels: { 50: 'Built-up' }, classFractionOfAoi: { 50: .6 } } } };
it('separates optical QA, historical class fractions and unavailable canopy without replacing nulls', async () => {
  vi.stubGlobal('fetch', vi.fn(async (request: Request) => new Response(JSON.stringify(new URL(request.url).pathname.endsWith('/layers') ? { items: [fixture] } : { items: [
    { ordinal: 1, cell_id: 'E100N100', value: -.25, null_reason: null, valid_fraction: .8, land_cover_null_reason: null, class_fractions: { 50: .6 } },
    { ordinal: 2, cell_id: 'E200N100', value: null, null_reason: 'INSUFFICIENT_VALID_OPTICAL_COVERAGE', valid_fraction: .1, land_cover_null_reason: 'INSUFFICIENT_LAND_COVER_COVERAGE', class_fractions: null },
  ], nextCursor: null }), { headers: { 'Content-Type': 'application/json' } })));
  const select = vi.fn(); const user = userEvent.setup();
  render(<VegetationLayers projectId="SYNTHETIC-fixture" aoiVersionId="fixture-aoi" onLayer={select} />);
  await screen.findByText(/1 accepted optical cells of 2/);
  expect(screen.getByLabelText('NDVI raster')).not.toBeChecked();
  expect(screen.getByText(/Historical alignment: false/)).toBeVisible();
  expect(screen.getByText(/Canopy fraction unavailable/)).toBeVisible();
  await user.click(screen.getByText('Accessible vegetation cell table'));
  expect(await screen.findByRole('table')).toHaveTextContent('-0.2500');
  expect(screen.getByRole('table')).toHaveTextContent('Unavailable');
  expect(screen.getByRole('table')).toHaveTextContent('Built-up 60.0%');
  expect(screen.getByRole('table')).toHaveTextContent('INSUFFICIENT_LAND_COVER_COVERAGE');
  await user.click(screen.getByLabelText('NDVI raster'));
  expect(select).toHaveBeenLastCalledWith(expect.objectContaining({ raster: true, runId: 'fixture-run' }));
});
it('shows service failure and a retry action without invented evidence', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: 'Optical evidence unavailable' }), { status: 503, headers: { 'Content-Type': 'application/problem+json' } })));
  render(<VegetationLayers projectId="SYNTHETIC-fixture" aoiVersionId="fixture-aoi" onLayer={vi.fn()} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Optical evidence unavailable');
  expect(screen.getByRole('button', { name: 'Refresh vegetation layers' })).toBeEnabled();
  expect(screen.queryByRole('table')).not.toBeInTheDocument();
});
