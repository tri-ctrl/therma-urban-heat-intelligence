import { describe, expect, it, vi } from 'vitest';
import { createThermaClient } from './client';

describe('Planned project API transport', () => {
  it('fails before transport when authentication is unavailable', async () => {
    const transport = vi.fn<typeof fetch>();
    const client = createThermaClient(async () => null, transport);
    await expect(client.GET('/projects')).rejects.toThrow('Authentication is required.');
    expect(transport).not.toHaveBeenCalled();
  });

  it('rejects per-request origin overrides before revealing a bearer token', async () => {
    const transport = vi.fn<typeof fetch>();
    const tokenProvider = vi.fn(async () => 'synthetic-unit-test-token');
    const client = createThermaClient(tokenProvider, transport);
    await expect(client.GET('/projects', { baseUrl: 'https://untrusted.invalid/api/v1' }))
      .rejects.toThrow('The project API must use the same origin.');
    expect(tokenProvider).not.toHaveBeenCalled();
    expect(transport).not.toHaveBeenCalled();
  });

  it('sends an in-memory token with explicit project path and preserves unavailable error details', async () => {
    const projectId = '11111111-1111-4111-8111-111111111111';
    const transport = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      type: 'about:blank', title: 'Project not found', status: 404,
    }), { status: 404, headers: { 'Content-Type': 'application/problem+json' } }));
    const client = createThermaClient(async () => 'synthetic-unit-test-token', transport);
    const result = await client.GET('/projects/{projectId}/aois', { params: { path: { projectId } } });
    const request = transport.mock.calls[0][0] as Request;
    expect(request.url).toBe(`${window.location.origin}/api/v1/projects/${projectId}/aois`);
    expect(request.headers.get('Authorization')).toBe('Bearer synthetic-unit-test-token');
    expect(request.cache).toBe('no-store');
    expect(request.redirect).toBe('error');
    expect(result.error?.status).toBe(404);
    expect(localStorage.length).toBe(0);
  });
});
