import { describe, it, expect } from 'vitest';
import { parseGeometry, parseObjectGeometry } from './geometry';
it('preserves mapped point/line geometry and rejects malformed spatial support', () => {
  const point = { type: 'Point', coordinates: [54.4, 24.4] };
  const line = { type: 'LineString', coordinates: [[54.4, 24.4], [54.41, 24.41]] };
  expect(parseObjectGeometry(point)).toEqual(point); expect(parseObjectGeometry(line)).toEqual(line);
  for (const g of [{ type: 'Point', coordinates: [] }, { type: 'LineString', coordinates: [[54.4, 24.4]] },
    { type: 'Point', coordinates: [54.4, NaN] }, { type: 'MultiLineString', coordinates: [] }]) expect(() => parseObjectGeometry(g)).toThrow();
});
describe('AOI boundary parsing', () => {
  const ring = [[54.4, 24.4], [54.41, 24.4], [54.41, 24.41], [54.4, 24.4]];
  it('preserves closed WGS84 Polygon and MultiPolygon coordinates', () => {
    for (const geometry of [{ type: 'Polygon', coordinates: [ring] }, { type: 'MultiPolygon', coordinates: [[ring]] }]) expect(parseGeometry(geometry)).toEqual(geometry);
  });
  it('rejects malformed, out-of-range, empty and unclosed coordinates', () => {
    for (const geometry of [null, {}, { type: 'Point', coordinates: [54,24] }, { type: 'Polygon', coordinates: [] },
      { type: 'Polygon', coordinates: [[[54,24],[55,24],[55,25],[54,25]]] },
      { type: 'Polygon', coordinates: [[[181,24],[55,24],[55,25],[181,24]]] },
      { type: 'Polygon', coordinates: [[[54,24,0],[55,24],[55,25],[54,24,0]]] }]) expect(() => parseGeometry(geometry)).toThrow();
  });
  it('bounds total vertices before passing data to MapLibre', () => {
    expect(() => parseGeometry({ type: 'Polygon', coordinates: [Array.from({ length: 10001 }, () => [54,24])] })).toThrow();
  });
});
