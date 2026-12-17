import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { FindingEvidence } from './FindingEvidence';
import type { components } from './api/generated';
vi.mock('./identity', () => ({ accessToken: async () => 'SYNTHETIC-token' }));
afterEach(() => vi.unstubAllGlobals());
const product: components['schemas']['AnalyticalProduct'] = { state: 'EXPLORATORY', reviewStatus: 'PENDING', independentValidation: 'NOT_PERFORMED', operationalUse: false,
  limitations: ['SYNTHETIC fixture; weather NOT_ESTABLISHED'], provenance: [{ runId: 'SYNTHETIC-run', manifestSha256: 'a'.repeat(64), algorithm: {}, sourceSummary: {} }] };
it('opens exact dated source evidence and authenticated manifest without inventing confidence', async () => {
  const fetch = vi.fn(async (req: Request) => {
    expect(req.headers.get('Authorization')).toBe('Bearer SYNTHETIC-token');
    expect(req.url).toContain('/runs/SYNTHETIC-run/manifest');
    return new Response('{"source":"SYNTHETIC_MANIFEST"}', { headers: { 'Content-Type': 'application/json' } });
  });
  vi.stubGlobal('fetch', fetch);
  render(<FindingEvidence label="fixture observation" sourceEvidence={{ value: 0, sourceAcquiredAt: '2023-09-24', nullReason: null }} product={product} />);
  await userEvent.click(screen.getByText('Evidence for fixture observation'));
  expect(screen.getByLabelText('Evidence and limitations for fixture observation')).toHaveTextContent('2023-09-24');
  expect(screen.getByText(/Uncertainty is not fully quantified/)).toBeVisible();
  await userEvent.click(screen.getByRole('button', { name: /Read source manifest/ }));
  expect(await screen.findByLabelText('Source manifest for fixture observation')).toHaveTextContent('SYNTHETIC_MANIFEST');
});
it('preserves failed manifest access and supports explicit retry', async () => {
  let fail = true;
  vi.stubGlobal('fetch', vi.fn(async () => new Response(fail ? '{"detail":"Manifest unavailable for test"}' : '{"source":"SYNTHETIC"}', { status: fail ? 503 : 200, headers: { 'Content-Type': 'application/json' } })));
  render(<FindingEvidence label="fixture" sourceEvidence={null} product={product} />);
  await userEvent.click(screen.getByText('Evidence for fixture'));
  await userEvent.click(screen.getByRole('button', { name: /Read source manifest/ }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Manifest unavailable for test');
  fail = false; await userEvent.click(screen.getByRole('button', { name: /Read source manifest/ }));
  expect(await screen.findByLabelText('Source manifest for fixture')).toHaveTextContent('SYNTHETIC');
});
it('keeps missing lineage explicit and filters unrelated source runs', async () => {
  render(<FindingEvidence label="missing fixture" sourceEvidence={{ value: null, nullReason: 'MISSING' }} product={product} runIds={['different-run']} />);
  await userEvent.click(screen.getByText('Evidence for missing fixture'));
  expect(screen.getByText('Source lineage unavailable for this finding.')).toBeVisible();
  expect(screen.queryByRole('button')).toBeNull();
  expect(screen.getByLabelText('Evidence and limitations for missing fixture')).toHaveTextContent('"value": null');
});
