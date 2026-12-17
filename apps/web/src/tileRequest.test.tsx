import { expect, it, vi } from 'vitest';
vi.mock('./identity', () => ({ identity: { token: 'SYNTHETIC-token' } }));
import { tileRequest } from './tileRequest';
it('sends the in-memory bearer only to same-origin scientific tiles', () => {
  const origin = window.location.origin;
  expect(tileRequest(`${origin}/api/v1/tiles/raster/12/1/1?runId=fixture`).headers?.Authorization).toBe('Bearer SYNTHETIC-token');
  expect(tileRequest('https://outside.example/api/v1/tiles/raster/12/1/1')).not.toHaveProperty('headers');
  expect(tileRequest(`${origin}/identity`)).not.toHaveProperty('headers');
  expect(tileRequest(`${origin}/api/v1/tiles/raster/1/0/0`).url).not.toContain('token');
  expect(tileRequest(`${origin}/api/v1/gis/tiles/urban/14/10668/7041?runId=fixture`).headers?.Authorization).toBe('Bearer SYNTHETIC-token');
  expect(tileRequest('https://outside.example/api/v1/gis/tiles/urban/1/0/0')).not.toHaveProperty('headers');
});

it('scopes population bearer headers to authorized same-origin count and density tile routes', () => {
  const origin = window.location.origin;
  for (const kind of ['count', 'density']) expect(tileRequest(`${origin}/api/v1/population/tiles/${kind}/14/10668/7041?runId=SYNTHETIC-fixture`).headers?.Authorization).toBe('Bearer SYNTHETIC-token');
  expect(tileRequest('https://outside.example/api/v1/population/tiles/count/1/0/0')).not.toHaveProperty('headers');
  expect(tileRequest(`${origin}/api/v1/population/exports`)).not.toHaveProperty('headers');
});
