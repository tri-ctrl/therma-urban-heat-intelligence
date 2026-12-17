/** In-flight GET sharing only: exact authorized identity, no settled response cache. */
export function boundedStudyTransport(fetcher: typeof fetch, concurrency = 4, queueLimit = 64): typeof fetch {
  type Entry = { controller: AbortController; users: number; started: boolean; run: () => void; promise: Promise<Response> };
  const entries = new Map<string, Entry>(); const queue: Entry[] = []; let active = 0;
  const drain = () => { while (active < concurrency && queue.length) { const next = queue.shift()!; if (!next.controller.signal.aborted) next.run(); } };
  return (async (input: RequestInfo | URL, init?: RequestInit) => {
    const request = input instanceof Request && !init ? input : new Request(input, init);
    if (request.method !== 'GET') return fetcher(request);
    if (request.signal.aborted) throw new DOMException('Obsolete study request', 'AbortError');
    // Authorization is already attached by client middleware. Different users/tokens/scopes never share.
    const key = JSON.stringify([request.url, [...request.headers.entries()].sort()]);
    let entry = entries.get(key);
    if (!entry) {
      if (queue.length >= queueLimit) throw new Error('Study request queue is busy. Retry the selected panel.');
      let resolve!: (r: Response) => void; let reject!: (e: unknown) => void;
      const promise = new Promise<Response>((yes, no) => { resolve = yes; reject = no; });
      const controller = new AbortController();
      entry = { controller, users: 0, started: false, promise, run: () => {
        entry!.started = true; active++;
        void fetcher(new Request(request, { signal: controller.signal })).then(resolve, reject).finally(() => {
          active--; if (entries.get(key) === entry) entries.delete(key); drain();
        });
      } };
      controller.signal.addEventListener('abort', () => {
        if (!entry!.started) { const index = queue.indexOf(entry!); if (index >= 0) queue.splice(index, 1); reject(new DOMException('Obsolete study request', 'AbortError')); }
        if (entries.get(key) === entry) entries.delete(key);
      }, { once: true });
      entries.set(key, entry); queue.push(entry); drain();
    }
    const shared = entry; shared.users++;
    return new Promise<Response>((resolve, reject) => {
      let settled = false;
      const detach = () => { request.signal.removeEventListener('abort', abort); if (--shared.users === 0 && !settled) shared.controller.abort(); };
      const abort = () => { if (settled) return; detach(); settled = true; reject(new DOMException('Obsolete study request', 'AbortError')); };
      request.signal.addEventListener('abort', abort, { once: true });
      shared.promise.then(response => { if (!settled) { settled = true; detach(); resolve(response.clone()); } }, error => { if (!settled) { settled = true; detach(); reject(error); } });
      if (request.signal.aborted) abort();
    });
  }) as typeof fetch;
}
const transports = new WeakMap<typeof fetch, typeof fetch>();
export function sharedStudyTransport(fetcher: typeof fetch) {
  let transport = transports.get(fetcher); if (!transport) { transport = boundedStudyTransport(fetcher); transports.set(fetcher, transport); } return transport;
}
