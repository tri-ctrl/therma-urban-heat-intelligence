import { useEffect, useMemo, useRef, useState } from 'react';
import type { Map as LibreMap } from 'maplibre-gl';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { parseObjectGeometry } from './geometry';
import { zoomGeometry, type MapGeometry } from './useGisMap';
import type { components } from './api/generated';
type QueryResult = import('openapi-typescript-helpers').Readable<components['schemas']['GisQueryResult']>;
type Position = [number, number];
export function GisQueryTools({ map, projectId, aoiVersionId, catalogueRunId, category, onTemporary, onDrawing, drawing, disabledDrawing }: {
  map: LibreMap | null; projectId: string; aoiVersionId: string; catalogueRunId: string; category: string;
  onTemporary: (geometry: MapGeometry) => void; onDrawing: (value: boolean) => void;
  drawing: boolean; disabledDrawing: boolean;
}) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [kind, setKind] = useState<'LineString' | 'Polygon' | 'Point'>('LineString'); const [radius, setRadius] = useState<0 | 100 | 300 | 500>(100);
  const setDrawing = onDrawing; const [vertices, setVertices] = useState<Position[]>([]);
  const [longitude, setLongitude] = useState(''); const [latitude, setLatitude] = useState(''); const [text, setText] = useState('');
  const [result, setResult] = useState<QueryResult | null>(null); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const operation = useRef<AbortController | null>(null);
  useEffect(() => () => { operation.current?.abort(); onDrawing(false); }, [onDrawing]);
  useEffect(() => { operation.current?.abort(); setResult(null); setError(''); onTemporary(null); setBusy(false); }, [projectId, aoiVersionId, catalogueRunId, category, onTemporary]);
  function invalidate() { operation.current?.abort(); setBusy(false); setResult(null); setError(''); }
  function add(position: Position) { invalidate(); setVertices(old => old.length < 256 ? [...old, position] : old); }
  useEffect(() => {
    if (!map || !drawing) return;
    const click = (e: { lngLat: { lng: number; lat: number } }) => add([Number(e.lngLat.lng.toFixed(7)), Number(e.lngLat.lat.toFixed(7))]);
    map.on('click', click); return () => { map.off('click', click); };
  }, [map, drawing]);
  useEffect(() => {
    if (!vertices.length) return;
    const geometry: GeoJSON.Geometry = kind === 'Point' ? { type: kind, coordinates: vertices.at(-1)! } : kind === 'Polygon' ? { type: kind, coordinates: [[...vertices, vertices[0]]] } : { type: 'LineString', coordinates: vertices };
    const preview: GeoJSON.Geometry = vertices.length === 1 ? { type: 'Point', coordinates: vertices[0] } : kind === 'Polygon' && vertices.length < 3 ? { type: 'LineString', coordinates: vertices } : geometry;
    setText(JSON.stringify(geometry)); onTemporary(preview);
  }, [vertices, kind, onTemporary]);
  const coordinateValid = longitude.trim() !== '' && latitude.trim() !== '' && Number.isFinite(Number(longitude)) && Number.isFinite(Number(latitude)) && Math.abs(Number(longitude)) <= 180 && Math.abs(Number(latitude)) <= 90;
  async function measure() {
    invalidate(); const controller = new AbortController(); operation.current = controller; setBusy(true); setDrawing(false); onDrawing(false);
    try {
      const geometry = parseObjectGeometry(JSON.parse(text));
      const r = await api.POST('/gis/query', { signal: controller.signal, body: { projectId, aoiVersionId, catalogueRunId: catalogueRunId || null, geometry, radiusMeters: kind === 'Point' ? radius : 0, category } });
      if (!r.data) throw new Error(r.error?.detail ?? 'Temporary query unavailable. Retry.');
      if (!controller.signal.aborted) { setResult(r.data); onTemporary(r.data.requested as MapGeometry); }
    } catch (e) { if (!controller.signal.aborted) setError(e instanceof Error ? e.message : 'Invalid temporary query.'); }
    finally { if (!controller.signal.aborted) setBusy(false); }
  }
  return <details className="gis-tools"><summary>Spatial query & metric measurement</summary><p>Temporary geometry · approved AOI unchanged. Maximum256vertices,25km²/100km, within5km of study. Objects are queried only inside retained support.</p>
    <label>Measurement tool<select value={kind} onChange={e => { invalidate(); setKind(e.target.value as typeof kind); setVertices([]); setText(''); onTemporary(null); }}><option value="LineString">Distance / line selection</option><option value="Polygon">Area / polygon selection</option><option value="Point">Supported radius selection</option></select></label>
    {kind === 'Point' && <label>Query radius<select value={radius} onChange={e => { invalidate(); setRadius(Number(e.target.value) as typeof radius); }}>{[0, 100, 300, 500].map(n => <option key={n} value={n}>{n} m</option>)}</select></label>}
    <div className="gis-row"><button disabled={disabledDrawing} aria-pressed={drawing} onClick={() => setDrawing(!drawing)}>Draw temporary geometry</button><button disabled={!vertices.length} onClick={() => { invalidate(); setVertices(v => v.slice(0, -1)); }}>Undo query vertex</button></div>
    <label>Query longitude<input type="number" step="any" value={longitude} onChange={e => setLongitude(e.target.value)} /></label><label>Query latitude<input type="number" step="any" value={latitude} onChange={e => setLatitude(e.target.value)} /></label>
    <div className="gis-row"><button disabled={!coordinateValid || vertices.length >= 255} onClick={() => add([Number(longitude), Number(latitude)])}>Add query coordinate</button><button disabled={!coordinateValid || !map} onClick={() => map?.jumpTo({ center: [Number(longitude), Number(latitude)], zoom: 16 })}>Navigate to coordinate</button></div>
    <p role="status">{vertices.length} vertices · {drawing ? 'Click map to add coordinates; run query when complete.' : 'Coordinate and GeoJSON entry available.'}</p>
    <label>Temporary geometry GeoJSON<textarea rows={4} value={text} onChange={e => { invalidate(); setText(e.target.value); }} /></label>
    <div className="gis-row"><button disabled={busy || !text} onClick={() => void measure()}>Measure & query</button><button disabled={!result} onClick={() => zoomGeometry(map, result?.requested as MapGeometry)}>Zoom to query</button><button onClick={() => { invalidate(); setVertices([]); setText(''); onTemporary(null); setDrawing(false); onDrawing(false); }}>Clear temporary query</button></div>
    {busy && <p role="status">Measuring bounded geometry…</p>}{error && <p role="alert">{error}</p>}
    {result && <section aria-label="Temporary measurement result"><p>Area {result.areaM2.toFixed(2)} m² · length/perimeter {result.lengthM.toFixed(2)} m · {result.crs}</p><p>{result.coverage === null ? result.coverageNullReason : `${(result.coverage * 100).toFixed(1)}% area inside approved AOI`}</p><p>{result.items.length} mapped matches on this bounded page{result.truncated ? ' · more than100 matches; narrow query' : ''}. Completeness unknown.</p><details><summary>Query evidence & coordinates</summary><pre tabIndex={0}>{JSON.stringify(result, null, 2)}</pre></details></section>}
  </details>;
}
