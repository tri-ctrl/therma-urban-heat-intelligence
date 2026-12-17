import type { components } from './api/generated';
type Geometry = components['schemas']['Geometry'];
type ObjectGeometry = components['schemas']['UrbanObjectGeometry'];
export function parseObjectGeometry(value: unknown): ObjectGeometry {
  const fail = (): never => { throw new Error('Mapped geometry requires valid bounded WGS84 positions.'); };
  if (!value || typeof value !== 'object') return fail();
  const g = value as Record<string, unknown>;
  if (g.type === 'Polygon' || g.type === 'MultiPolygon') return parseGeometry(g);
  if (Object.keys(g).some(k => !['type', 'coordinates'].includes(k))) return fail();
  let count = 0;
  function position(p: unknown) {
    if (!Array.isArray(p) || p.length !== 2 || !p.every(n => typeof n === 'number' && Number.isFinite(n)) || Math.abs(p[0]) > 180 || Math.abs(p[1]) > 90 || ++count > 10000) fail();
  }
  function positions(p: unknown, min: number) { if (!Array.isArray(p) || p.length < min) fail(); else p.forEach(position); }
  if (g.type === 'Point') position(g.coordinates);
  else if (g.type === 'MultiPoint') positions(g.coordinates, 1);
  else if (g.type === 'LineString') positions(g.coordinates, 2);
  else if (g.type === 'MultiLineString' && Array.isArray(g.coordinates) && g.coordinates.length) g.coordinates.forEach(p => positions(p, 2));
  else return fail();
  return g as ObjectGeometry;
}
export function parseGeometry(value: unknown): Geometry {
  const fail = (): never => { throw new Error('Use a closed WGS84 Polygon or MultiPolygon with at most 10,000 positions.'); };
  if (!value || typeof value !== 'object') return fail();
  const geometry = value as Record<string, unknown>;
  if (!['Polygon', 'MultiPolygon'].includes(String(geometry.type)) || Object.keys(geometry).some(key => !['type', 'coordinates'].includes(key))) return fail();
  let count = 0;
  const polygon = (polygon: unknown) => {
    if (!Array.isArray(polygon) || polygon.length < 1 || polygon.length > 100) return fail();
    for (const ring of polygon) {
      if (!Array.isArray(ring) || ring.length < 4) return fail();
      for (const point of ring) {
        if (!Array.isArray(point) || point.length !== 2 || !point.every(value => typeof value === 'number' && Number.isFinite(value)) || Math.abs(point[0]) > 180 || Math.abs(point[1]) > 90 || ++count > 10000) return fail();
      }
      if (ring[0][0] !== ring.at(-1)[0] || ring[0][1] !== ring.at(-1)[1]) return fail();
    }
  };
  if (geometry.type === 'Polygon') polygon(geometry.coordinates);
  else {
    if (!Array.isArray(geometry.coordinates) || geometry.coordinates.length < 1 || geometry.coordinates.length > 100) return fail();
    geometry.coordinates.forEach(polygon);
  }
  // Runtime validation restores fixed coordinate tuples widened by openapi-fetch's Readable type.
  return geometry as Geometry;
}
