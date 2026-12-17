import { useEffect, useMemo, useState } from 'react';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import type { components } from './api/generated';
export type HeatLayer = components['schemas']['TileLayer'] & { projectId: string; raster: boolean; vector: boolean };
function value<T>(response: { data?: T; error?: { detail?: string } }): T {
  if (!response.data) throw new Error(response.error?.detail ?? 'Layer request failed. Retry the connection.');
  return response.data;
}
export function HeatLayers({ projectId, aoiVersionId, onLayer }: { projectId: string; aoiVersionId: string; onLayer: (layer: HeatLayer | null) => void }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [layers, setLayers] = useState<components['schemas']['TileLayer'][]>([]);
  const [selected, setSelected] = useState('');
  const [raster, setRaster] = useState(true);
  const [vector, setVector] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [cells, setCells] = useState<components['schemas']['TileCell'][]>([]);
  const [cursor, setCursor] = useState<number | null>(null);
  const [evidence, setEvidence] = useState('');
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => { void accessToken().catch(() => setError('Sign-in expired. Sign in again to load tiles.')); }, 30000);
    return () => clearInterval(timer);
  }, []);
  const layer = layers.find(item => item.runId === selected);
  useEffect(() => {
    let active = true; setLoading(true); setError(''); setLayers([]); setSelected('');
    api.GET('/tiles/layers', { params: { query: { projectId, aoiVersionId } } }).then(response => {
      const data = value(response); if (active) { setLayers(data.items); setSelected(data.items[0]?.runId ?? ''); }
    }).catch(error => { if (active) setError(error.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [projectId, aoiVersionId, refresh]);
  useEffect(() => { onLayer(layer ? { ...layer, projectId, raster, vector } : null); }, [layer, projectId, raster, vector, onLayer]);
  useEffect(() => {
    let active = true; setCells([]); setCursor(null); setEvidence('');
    if (selected) api.GET('/tiles/cells', { params: { query: { projectId, runId: selected, limit: 50 } } }).then(response => {
      const data = value(response); if (active) { setCells(data.items); setCursor(data.nextCursor); }
    }).catch(error => { if (active) setError(error.message); });
    return () => { active = false; };
  }, [projectId, selected]);
  return <section aria-label="Observed surface temperature layers" className="heat-layers">
    <h3>Observed surface temperature</h3>
    <button disabled={loading} onClick={() => setRefresh(n => n + 1)}>Refresh map layers</button>
    {loading && <p role="status">Loading published map layers…</p>}
    {error && <p role="alert">{error}</p>}
    {!loading && !layers.length && <p>No published tile layers for this AOI version. Prepare layers from a published LST run in Data & Science.</p>}
    {layer && <>
      <label>Observation<select value={selected} onChange={e => setSelected(e.target.value)}>{layers.map(item => <option key={item.runId} value={item.runId}>{item.summary.sourceAcquiredAt} · {item.sourceRunId.slice(0, 8)}</option>)}</select></label>
      <div className="form-row"><label><input type="checkbox" checked={raster} onChange={e => setRaster(e.target.checked)} />LST raster</label><label><input type="checkbox" checked={vector} onChange={e => setVector(e.target.checked)} />100 m QA cell outlines</label></div>
      <p>OBSERVED · {layer.summary.sourceAcquiredAtDubai} · 100 m · °C · Review PENDING</p>
      <div className="heat-legend" role="img" aria-label="Fixed LST legend, 20 to 65 degrees Celsius" />
      <p>Fixed scale: 20 °C to 65 °C. Values outside the scale use end colors; the table retains exact values. Transparent cells have no accepted LST. QA outlines: green accepted, brown missing.</p>
      <p>{layer.summary.validCells} accepted of {layer.summary.aoiCells} AOI cells · {(layer.summary.acceptedGridAreaFraction * 100).toFixed(2)}% accepted AOI area. Surface skin temperature at overpass; air temperature and UTCI unavailable. Independent scientific validation NOT_PERFORMED.</p>
      <details><summary>Accessible LST cell table</summary><table><caption>Original 100 m cells · °C · explicit missing reasons</caption><thead><tr><th scope="col">Cell</th><th scope="col">LST °C</th><th scope="col">QA / missing reason</th></tr></thead><tbody>{cells.map(cell => <tr key={cell.ordinal}><th scope="row">{cell.cell_id}</th><td>{cell.value === null ? 'Unavailable' : cell.value.toFixed(3)}</td><td>{cell.null_reason ?? `Accepted · ${(cell.valid_fraction * 100).toFixed(1)}% valid land`}</td></tr>)}</tbody></table>
        {cursor !== null && <button onClick={() => { void api.GET('/tiles/cells', { params: { query: { projectId, runId: selected, cursor, limit: 50 } } }).then(response => { const data = value(response); setCells(data.items); setCursor(data.nextCursor); }).catch(error => setError(error.message)); }}>Next cell page</button>}
        <button onClick={() => { void api.GET('/tiles/cells', { params: { query: { projectId, runId: selected, limit: 50 } } }).then(response => { const data = value(response); setCells(data.items); setCursor(data.nextCursor); }).catch(error => setError(error.message)); }}>First cell page</button>
      </details>
      <button onClick={() => { void api.GET('/runs/{id}/manifest', { params: { path: { id: selected } } }).then(response => setEvidence(JSON.stringify(value(response), null, 2))).catch(error => setError(error.message)); }}>Map layer evidence</button>
      {evidence && <details open><summary>COG preparation and source lineage</summary><pre tabIndex={0} aria-label="Map layer manifest">{evidence}</pre></details>}
    </>}
  </section>;
}
