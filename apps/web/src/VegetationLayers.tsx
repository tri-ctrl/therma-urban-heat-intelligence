import type { Readable } from 'openapi-typescript-helpers';
import { useEffect, useMemo, useState } from 'react';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import type { components } from './api/generated';
export type VegetationLayer = Readable<components['schemas']['VegetationLayer']> & { projectId: string; raster: boolean; vector: boolean };
function value<T>(response: { data?: T; error?: { detail?: string } }): T {
  if (!response.data) throw new Error(response.error?.detail ?? 'Vegetation request failed. Retry the connection.');
  return response.data;
}
export function VegetationLayers({ projectId, aoiVersionId, onLayer }: { projectId: string; aoiVersionId: string; onLayer: (layer: VegetationLayer | null) => void }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [layers, setLayers] = useState<Readable<components['schemas']['VegetationLayer']>[]>([]);
  const [selected, setSelected] = useState('');
  const [raster, setRaster] = useState(false);
  const [vector, setVector] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [cells, setCells] = useState<components['schemas']['VegetationCell'][]>([]);
  const [cursor, setCursor] = useState<number | null>(null);
  const [evidence, setEvidence] = useState('');
  const [refresh, setRefresh] = useState(0);
  const layer = layers.find(item => item.runId === selected);
  useEffect(() => {
    let active = true; setLoading(true); setError(''); setLayers([]); setSelected('');
    api.GET('/vegetation/layers', { params: { query: { projectId, aoiVersionId } } }).then(response => {
      const data = value(response); if (active) { setLayers(data.items); setSelected(data.items[0]?.runId ?? ''); }
    }).catch(error => { if (active) setError(error.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [projectId, aoiVersionId, refresh]);
  useEffect(() => { onLayer(layer ? { ...layer, projectId, raster, vector } : null); }, [layer, projectId, raster, vector, onLayer]);
  const loadCells = async (after = 0) => value(await api.GET('/vegetation/cells', { params: { query: { projectId, runId: selected, cursor: after, limit: 50 } } }));
  useEffect(() => {
    let active = true; setCells([]); setCursor(null); setEvidence('');
    if (selected) loadCells().then(data => { if (active) { setCells(data.items); setCursor(data.nextCursor); } }).catch(error => { if (active) setError(error.message); });
    return () => { active = false; };
  }, [projectId, selected]);
  const summary = layer?.summary;
  return <section aria-label="Vegetation and historical land cover" className="heat-layers">
    <h3>Vegetation & land cover</h3>
    <button disabled={loading} onClick={() => setRefresh(n => n + 1)}>Refresh vegetation layers</button>
    {loading && <p role="status">Loading vegetation evidence…</p>}
    {error && <p role="alert">{error}</p>}
    {!loading && !layers.length && <p>No published vegetation run for this AOI. Compute from acquired Sentinel originals in Data & Science.</p>}
    {layer && summary && <>
      <label>Optical observation<select value={selected} onChange={e => setSelected(e.target.value)}>{layers.map(item => <option key={item.runId} value={item.runId}>{item.summary.sourceAcquiredAt} · {item.runId.slice(0, 8)}</option>)}</select></label>
      <div className="form-row"><label><input type="checkbox" checked={raster} onChange={e => setRaster(e.target.checked)} />NDVI raster</label><label><input type="checkbox" checked={vector} onChange={e => setVector(e.target.checked)} />Optical QA cell outlines</label></div>
      <p>OBSERVED NDVI · {summary.sourceAcquiredAtDubai} · unitless · native optical 10 m, QA 20 m, analysis 100 m · Review PENDING</p>
      <div className="ndvi-legend" role="img" aria-label="Fixed NDVI legend, minus one to plus one" />
      <p>Fixed NDVI scale: −1 to +1. Transparent cells have no accepted optical observation. QA outlines: green accepted, brown missing.</p>
      <p>{summary.acceptedCells} accepted optical cells of {summary.aoiCells} · {(summary.acceptedGridAreaFraction * 100).toFixed(2)}% accepted AOI area. Optical QA differs from thermal QA.</p>
      {summary.acceptedCells === 0 && <p role="status">No accepted optical observations. Values remain unavailable.</p>}
      <p>MODELLED land-cover context · ESA WorldCover {summary.landCover.sourceVintage}, v200 · CC BY 4.0 · 10 m nominal native sampling. This historical classification precedes the approved 2023–2026 summer study. Historical alignment: false; study-period paired inference disabled.</p>
      <p>{summary.landCover.acceptedCells} accepted land-cover cells · {(summary.landCover.validClassifiedAreaFraction * 100).toFixed(2)}% classified AOI area. Missing or invalid source pixels and incomplete coverage remain explicit.</p>
      <p>Canopy fraction unavailable. NDVI and tree-cover class area do not establish canopy fraction or impervious fraction. Independent scientific validation NOT_PERFORMED.</p>
      <details><summary>Historical land-cover area fractions</summary><ul>{Object.entries(summary.landCover.classFractionOfAoi).filter(([, fraction]) => fraction > 0).map(([code, fraction]) => <li key={code}>{summary.landCover.classLabels[code]}: {(fraction * 100).toFixed(2)}% of the AOI</li>)}</ul><p>Fractions use the total AOI area, including missing area in the denominator. No contemporary change or cooling inference.</p></details>
      <details><summary>Accessible vegetation cell table</summary><table><caption>100 m NDVI and historical land-cover fractions · explicit missing reasons</caption><thead><tr><th scope="col">Cell</th><th scope="col">NDVI</th><th scope="col">Optical QA</th><th scope="col">2021 land cover</th></tr></thead><tbody>{cells.map(cell => <tr key={cell.ordinal}><th scope="row">{cell.cell_id}</th><td>{cell.value === null ? 'Unavailable' : cell.value.toFixed(4)}</td><td>{cell.null_reason ?? `Accepted · ${(cell.valid_fraction * 100).toFixed(1)}% valid`}</td><td>{cell.land_cover_null_reason ?? Object.entries(cell.class_fractions ?? {}).map(([code, fraction]) => `${summary.landCover.classLabels[code]} ${(fraction * 100).toFixed(1)}%`).join('; ')}</td></tr>)}</tbody></table>
        {cursor !== null && <button onClick={() => { void loadCells(cursor).then(data => { setCells(data.items); setCursor(data.nextCursor); }).catch(error => setError(error.message)); }}>Next vegetation cell page</button>}
      </details>
      <button onClick={() => { void api.GET('/runs/{id}/manifest', { params: { path: { id: selected } } }).then(response => setEvidence(JSON.stringify(value(response), null, 2))).catch(error => setError(error.message)); }}>Vegetation source evidence</button>
      {evidence && <details open><summary>Optical QA, land-cover source and processing lineage</summary><pre tabIndex={0} aria-label="Vegetation manifest">{evidence}</pre></details>}
    </>}
  </section>;
}
