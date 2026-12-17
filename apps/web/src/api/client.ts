import createClient from 'openapi-fetch';
import { sharedStudyTransport } from './studyTransport';
import type { paths } from './generated';

/** Same-origin domain API transport. Access tokens stay in the identity provider's memory. */
export function createThermaClient(getAccessToken: () => Promise<string | null>, fetcher = globalThis.fetch) {
  const origin = window.location.origin;
  const client = createClient<paths>({ baseUrl: `${origin}/api/v1`, fetch: sharedStudyTransport(fetcher),
    cache: 'no-store', credentials: 'same-origin', redirect: 'error' });
  client.use({
    async onRequest({ request }) {
      const url = new URL(request.url);
      if (url.origin !== origin || !url.pathname.startsWith('/api/v1/')) {
        throw new Error('The project API must use the same origin.');
      }
      const token = await getAccessToken();
      if (!token?.trim()) throw new Error('Authentication is required.');
      request.headers.set('Authorization', `Bearer ${token}`);
      return request;
    },
  });
  return client;
}
