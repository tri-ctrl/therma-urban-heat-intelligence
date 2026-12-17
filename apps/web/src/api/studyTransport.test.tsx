import { expect, it, vi } from 'vitest';
import { boundedStudyTransport } from './studyTransport';
const request = (url = 'http://localhost/api/v1/study/snapshot?projectId=one', token = 'unit-token', signal?: AbortSignal) => new Request(url, { headers: { Authorization: `Bearer ${token}` }, signal });
it('bounds concurrent reads and shares only exact authorized request identities', async () => {
  const pending: (() => void)[] = []; let active = 0; let maximum = 0;
  const fetcher = vi.fn(async () => { active++; maximum = Math.max(active, maximum); await new Promise<void>(r => pending.push(r)); active--; return new Response('unit-fixture'); });
  const transport = boundedStudyTransport(fetcher, 2);
  const first = transport(request()); const duplicate = transport(request()); const differentUser = transport(request(undefined, 'other-user')); const differentSource = transport(request('http://localhost/api/v1/study/snapshot?projectId=two'));
  expect(fetcher).toHaveBeenCalledTimes(2); expect(maximum).toBe(2); pending.shift()!(); await first; await duplicate;
  await vi.waitFor(() => expect(fetcher).toHaveBeenCalledTimes(3)); pending.splice(0).forEach(r => r()); await Promise.all([differentUser, differentSource]); expect(maximum).toBe(2);
});
it('detaches an obsolete consumer without cancelling another consumer, and caches no settled data', async () => {
  let finish!: () => void; let underlying!: AbortSignal;
  const fetcher = vi.fn(async (r: RequestInfo | URL) => { underlying = (r as Request).signal; await new Promise<void>(r => { finish = r; }); return new Response('unit-fixture'); });
  const transport = boundedStudyTransport(fetcher); const cancel = new AbortController(); const first = transport(request(undefined, undefined, cancel.signal)); const second = transport(request());
  cancel.abort(); await expect(first).rejects.toMatchObject({ name: 'AbortError' }); expect(underlying.aborted).toBe(false); finish(); expect(await (await second).text()).toBe('unit-fixture');
  const next = transport(request()); expect(fetcher).toHaveBeenCalledTimes(2); finish(); await next;
});
it('aborts unused active work and removes obsolete queued requests', async () => {
  const signals: AbortSignal[] = []; const fetcher = vi.fn(async (r: RequestInfo | URL) => { signals.push((r as Request).signal); return new Promise<Response>((_, reject) => (r as Request).signal.addEventListener('abort', () => reject(new DOMException('Obsolete', 'AbortError')))); });
  const transport = boundedStudyTransport(fetcher, 1); const first = new AbortController(); const queued = new AbortController();
  const a = transport(request(undefined, undefined, first.signal)); const b = transport(request('http://localhost/api/v1/study/snapshot?projectId=two', undefined, queued.signal));
  queued.abort(); first.abort(); await expect(a).rejects.toMatchObject({ name: 'AbortError' }); await expect(b).rejects.toMatchObject({ name: 'AbortError' }); expect(signals[0].aborted).toBe(true); expect(fetcher).toHaveBeenCalledTimes(1);
});
