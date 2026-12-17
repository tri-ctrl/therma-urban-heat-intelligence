import { afterEach, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { UrbanObjectCatalogue } from './UrbanObjectCatalogue';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token' }));
afterEach(() => vi.unstubAllGlobals());
const summary = { objectCount: 1, inputFeatureCount: 2, excluded: { OUTSIDE_APPROVED_AOI: 1 }, snapshotAt: '2026-12-03T23:00:51Z', attribution: 'OSM contributors', categoryCounts: { SCHOOL: 1 } };
const record = { id: 'synthetic-id', sourceId: 'osm:node:1', sourceVersion: 2, sourceUpdatedAt: null, timestampNullReason: 'SOURCE_TIMESTAMP_UNAVAILABLE', categories: ['SCHOOL'], geometry: { type: 'Point', coordinates: [54.4,24.4] }, sourceSha256: 'fixture-hash' };
it('shows mapped identity, missing timestamp, geometry and lineage without occupancy inference; filters categories', async () => {
  const fetcher = vi.fn(async (request: Request) => {
    const url = new URL(request.url);
    return new Response(JSON.stringify(url.pathname.endsWith('/catalogues') ? { items: [{ runId: 'fixture', summary }] } : { items: url.searchParams.get('category') === 'HOSPITAL' ? [] : [record], nextCursor: null }), { headers: { 'Content-Type': 'application/json' } });
  });
  vi.stubGlobal('fetch', fetcher); const user = userEvent.setup();
  render(<UrbanObjectCatalogue projectId="SYNTHETIC" aoiVersionId="fixture-aoi" />);
  expect(await screen.findByText(/Completeness UNKNOWN/)).toBeVisible();
  expect(screen.getByText(/Mapped records do not measure occupancy/)).toBeVisible();
  await user.click(await screen.findByText('Accessible urban object table'));
  expect(screen.getByRole('table')).toHaveTextContent('osm:node:1');
  await user.click(screen.getByText('Point · Source details'));
  expect(screen.getByLabelText('Source record osm:node:1')).toHaveTextContent('SOURCE_TIMESTAMP_UNAVAILABLE');
  expect(screen.getByLabelText('Source record osm:node:1')).toHaveTextContent('fixture-hash');
  await user.selectOptions(screen.getByLabelText('Object category'), 'HOSPITAL');
  expect(await screen.findByText(/No mapped objects in this catalogue category/)).toBeVisible();
  expect(fetcher.mock.calls.some(([r]) => new URL(r.url).searchParams.get('category') === 'HOSPITAL')).toBe(true);
});
it('clears prior objects on an AOI change and reports empty and retryable error states', async () => {
  let failing = false;
  vi.stubGlobal('fetch', vi.fn(async (r: Request) => new Response(JSON.stringify(failing ? { detail: 'Catalogue unavailable' } : new URL(r.url).searchParams.get('aoiVersionId') === 'empty' ? { items: [] } : new URL(r.url).pathname.endsWith('/catalogues') ? { items: [{ runId: 'fixture', summary }] } : { items: [record], nextCursor: null }), { status: failing ? 503 : 200, headers: { 'Content-Type': 'application/json' } })));
  const { rerender } = render(<UrbanObjectCatalogue projectId="SYNTHETIC" aoiVersionId="first" />);
  await screen.findByText('Accessible urban object table');
  rerender(<UrbanObjectCatalogue projectId="SYNTHETIC" aoiVersionId="empty" />);
  expect(await screen.findByText('No published urban object catalogue for this AOI.')).toBeVisible();
  expect(screen.queryByRole('table')).not.toBeInTheDocument();
  failing = true; await userEvent.click(screen.getByRole('button', { name: 'Refresh urban objects' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Catalogue unavailable');
  await waitFor(() => expect(screen.getByRole('button', { name: 'Refresh urban objects' })).toBeEnabled());
});
