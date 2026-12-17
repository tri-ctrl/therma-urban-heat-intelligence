import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HeatDiagnosis } from './HeatDiagnosis';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token' }));
afterEach(() => vi.unstubAllGlobals());
const props = { projectId: 'SYNTHETIC', aoiVersionId: 'fixture', hotspotRunId: 'hotspot', catalogueRunId: 'objects',
  componentId: 'a'.repeat(64), lstRunId: 'thermal', vegetationRunId: 'optical', bufferMeters: 100 };
function fixture(component = props.componentId) {
  return { componentId: component, findings: [
    { kind: 'thermal', value: 0, nullReason: null, sourceEvidence: { sourceAcquiredAt: '2023-09-24T06:46:36Z' } },
    { kind: 'vegetation', value: -.2, nullReason: null, sourceEvidence: { sourceAcquiredAt: '2023-09-30T07:02:46Z' } }],
    mappedContextAssociation: { mappedObjectCount: 0, nullReason: null },
    vegetationHeatAssociation: { coefficient: null, nullReason: 'PAIRED_INFERENCE_DISABLED' },
    missingEvidence: ['Canopy evidence unavailable'], product: { limitations: ['Weather NOT_ESTABLISHED'] } };
}
function response(data: unknown, status = 200) { return new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } }); }
it('keeps real zero, negative NDVI, separate dates and unavailable associations explicit', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => response(fixture())));
  render(<HeatDiagnosis {...props} />);
  expect(await screen.findByText(/0.00 · source 2023-09-24/)).toBeVisible();
  expect(screen.getByText(/-0.200 · source 2023-09-30/)).toBeVisible();
  expect(screen.getByText(/0 distinct mapped objects/)).toHaveTextContent('completeness and occupancy are unknown');
  expect(screen.getByText('Unavailable: PAIRED_INFERENCE_DISABLED')).toBeVisible();
  await userEvent.click(screen.getByText('Diagnosis evidence and missing inputs'));
  expect(screen.getByLabelText('Heat diagnosis evidence')).toHaveTextContent('"coefficient": null');
  expect(screen.getByText('Weather NOT_ESTABLISHED')).toBeVisible();
});
it('removes stale diagnosis on component change and retries an actual API error', async () => {
  let fail = false;
  vi.stubGlobal('fetch', vi.fn(async (req: Request) => fail ? response({ detail: 'Diagnosis temporarily unavailable' }, 503) : response(fixture(new URL(req.url).searchParams.get('componentId')!))));
  const { rerender } = render(<HeatDiagnosis {...props} />);
  await screen.findByText(/Component aaaaaaaaaaaa/);
  fail = true; rerender(<HeatDiagnosis {...props} componentId={'b'.repeat(64)} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Diagnosis temporarily unavailable');
  expect(screen.queryByText(/Component aaaaaaaaaaaa/)).toBeNull();
  fail = false; await userEvent.click(screen.getByRole('button', { name: 'Refresh heat diagnosis' }));
  expect(await screen.findByText(/Component bbbbbbbbbbbb/)).toBeVisible();
});
it('renders a missing measurement with its reason without changing it to zero', async () => {
  const data = fixture();
  const missing = { ...data, findings: [{ ...data.findings[0], value: null, nullReason: 'NO_VALID_COMPONENT_OBSERVATIONS' }] };
  vi.stubGlobal('fetch', vi.fn(async () => response(missing)));
  render(<HeatDiagnosis {...props} />);
  expect(await screen.findByText(/Unavailable: NO_VALID_COMPONENT_OBSERVATIONS/)).toBeVisible();
  expect(screen.queryByText(/0.00 · source/)).toBeNull();
});
