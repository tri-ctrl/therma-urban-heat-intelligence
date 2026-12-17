import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { JobsPanel } from './JobsPanel';
vi.mock('./identity', () => ({ accessToken: async () => 'explicit-unit-fixture' }));
const fetcher = vi.fn(async (request: Request) => new URL(request.url).pathname.endsWith('/ingestion/runs')
  ? new Response(JSON.stringify({ detail: 'An exact approved active REAL AOI version is required' }), { status: 422, headers: { 'Content-Type': 'application/problem+json' } })
  : new Response(JSON.stringify({ items: [], nextCursor: null }), { headers: { 'Content-Type': 'application/json' } }));
beforeEach(() => { vi.stubGlobal('fetch', fetcher); fetcher.mockClear(); });
afterEach(() => vi.unstubAllGlobals());
const props = { projectId: '30000000-0000-4000-8000-000000000001', aoiVersionId: '40000000-0000-4000-8000-000000000001', datasets: [], canWrite: true, disabled: false, onBusy: vi.fn() };
it('preserves source and selected AOI when the server rejects unapproved acquisition', async () => {
  const user = userEvent.setup(); render(<JobsPanel {...props} dataMode="REAL" />);
  await user.selectOptions(screen.getByLabelText('Public source'), 'SENTINEL2');
  await user.click(screen.getByRole('button', { name: 'Acquire public data' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('exact approved active REAL AOI');
  expect(screen.getByLabelText('Public source')).toHaveValue('SENTINEL2');
  const request = fetcher.mock.calls.map(([request]) => request).find(request => request.method === 'POST')!;
  expect(await request.json()).toMatchObject({ projectId: props.projectId, aoiVersionId: props.aoiVersionId, provider: 'SENTINEL2', config: { maxScenes: 1, maxCloudPercent: 20 } });
  expect(screen.queryByText(/validated result/i)).not.toBeInTheDocument();
});
it('keeps real acquisition out of synthetic projects and disables it without an AOI', async () => {
  const { rerender } = render(<JobsPanel {...props} dataMode="SYNTHETIC" />);
  expect(screen.queryByRole('form', { name: 'Public data acquisition' })).not.toBeInTheDocument();
  rerender(<JobsPanel {...props} aoiVersionId={undefined} dataMode="REAL" />);
  await waitFor(() => expect(screen.getByRole('button', { name: 'Acquire public data' })).toBeDisabled());
});
