import { identity } from './identity';
/** Attach the current in-memory token only to same-origin scientific tile requests. */
export function tileRequest(url: string) {
  const target = new URL(url, window.location.origin);
  if (target.origin === window.location.origin && (/^\/api\/v1\/tiles\/(raster|vector)\//.test(target.pathname) || /^\/api\/v1\/gis\/tiles\//.test(target.pathname) || /^\/api\/v1\/population\/tiles\/(count|density)\//.test(target.pathname))) {
    return { url: target.href, headers: { Authorization: `Bearer ${identity.token ?? ''}` }, cache: 'no-store' as RequestCache };
  }
  return { url };
}
