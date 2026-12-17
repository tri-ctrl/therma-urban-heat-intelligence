import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { StudyProvider, useStudy } from './StudyContext';
vi.mock('./identity', () => ({ identity: { subject: 'unit-member' }, accessToken: async () => 'synthetic-unit-token' }));
const key = 'therma:study:v3:unit-member:project:aoi';
function Consumer() { const s = useStudy(); return <><output>{s.selection.thermal || 'none'} · {s.mode}</output><button onClick={() => s.select({ thermal: 'explicit-source' })}>Choose source</button><button onClick={s.refresh}>Refresh</button><button onClick={() => s.setMode('Act')}>Act</button>{s.error && <p role="alert">{s.error}</p>}</>; }
const request = vi.fn(async (_request: Request): Promise<Response> => new Response(JSON.stringify({ thermal: [{ runId: 'default-source' }], vegetation: [], hotspots: [], catalogues: [] }), { headers: { 'Content-Type': 'application/json' } }));
beforeEach(() => { sessionStorage.clear(); localStorage.clear(); request.mockClear(); vi.stubGlobal('fetch', request); }); afterEach(() => vi.unstubAllGlobals());
it('preserves an explicit source across modes and inventory refreshes', async () => {
  const u = userEvent.setup(); render(<StudyProvider projectId="project" aoiVersionId="aoi"><Consumer /></StudyProvider>);
  await screen.findByText('default-source · Explore'); await u.click(screen.getByText('Choose source')); await u.click(screen.getByText('Act')); await u.click(screen.getByText('Refresh'));
  await waitFor(() => expect(request).toHaveBeenCalledTimes(2)); expect(screen.getByText('explicit-source · Act')).toBeInTheDocument();
});
it('retains stale saved source instead of silently substituting the first published source', async () => {
  sessionStorage.setItem(key, JSON.stringify({ thermal: 'unavailable-source' })); render(<StudyProvider projectId="project" aoiVersionId="aoi"><Consumer /></StudyProvider>);
  await screen.findByText('unavailable-source · Explore'); expect(sessionStorage.getItem(key)).not.toContain('synthetic-unit-token');
});
it('aborts obsolete snapshot reads when the study unmounts', async () => {
  let signal: AbortSignal | undefined; request.mockImplementationOnce(async (req: Request) => { signal = req.signal; return new Promise(() => {}); });
  const view = render(<StudyProvider projectId="project" aoiVersionId="aoi"><Consumer /></StudyProvider>);
  await waitFor(() => expect(request).toHaveBeenCalled()); view.unmount(); expect(signal?.aborted).toBe(true);
});
