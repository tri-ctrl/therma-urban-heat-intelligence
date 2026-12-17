import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ExposureSummary } from './ExposureSummary';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token' }));
afterEach(() => vi.unstubAllGlobals());
const props = { projectId: 'SYNTHETIC', aoiVersionId: 'fixture', hotspotRunId: 'hotspot', catalogueRunId: 'objects',
  componentId: 'a'.repeat(64), lstRunId: 'thermal', vegetationRunId: 'optical', bufferMeters: 100 };
it('shows mapped zero separately from unavailable residential population and unknown occupancy', async () => {
  const fixture = { componentId: props.componentId, facilityIndicators: [{ category: 'SCHOOL', mappedObjectCount: 0, unionLengthM: null }],
    residentialPopulationProxy: { value: null, nullReason: 'LICENSED_DATED_POPULATION_COUNT_GRID_UNAVAILABLE' },
    limitations: ['No population execution'], product: { limitations: ['Weather NOT_ESTABLISHED'] } };
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(fixture), { headers: { 'Content-Type': 'application/json' } })));
  render(<ExposureSummary {...props} />);
  expect(await screen.findByText('0', { selector: 'dd' })).toBeVisible();
  expect(screen.getByText(/Unavailable: LICENSED_DATED_POPULATION_COUNT_GRID_UNAVAILABLE/)).toBeVisible();
  expect(screen.getByText(/Actual occupancy is unknown/)).toBeVisible();
  await userEvent.click(screen.getByText('Exposure evidence and limitations'));
  expect(screen.getByLabelText('Exposure indicator evidence')).toHaveTextContent('"value": null');
});
it('reports unavailable transport and offers retry', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response('{"detail":"Exposure unavailable for test"}', { status: 503, headers: { 'Content-Type': 'application/problem+json' } })));
  render(<ExposureSummary {...props} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Exposure unavailable for test');
  expect(screen.getByRole('button', { name: 'Refresh exposure indicators' })).toBeEnabled();
});
