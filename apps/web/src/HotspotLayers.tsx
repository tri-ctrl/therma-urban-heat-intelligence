import { useEffect, useMemo, useState } from 'react';
import type { Readable } from 'openapi-typescript-helpers';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import type { components } from './api/generated';
type Layer = Readable<components['schemas']['HotspotLayer']>;
function value<T>(r: { data?: T; error?: { detail?: string } }): T {
  if (!r.data) throw new Error(r.error?.detail ?? 'Hotspot evidence unavailable. Retry the connection.');
  return r.data;
}
export function HotspotLayers({ projectId, aoiVersionId }: { projectId: string; aoiVersionId: string }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [layers, setLayers] = useState<Layer[]>([]);
  const [selected, setSelected] = useState('');
  const [cells, setCells] = useState<components['schemas']['HotspotCell'][]>([]);
  const [cursor, setCursor] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [evidence, setEvidence] = useState('');
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true; setLoading(true); setError(''); setLayers([]); setSelected('');
    api.GET('/hotspots/layers', { params: { query: { projectId, aoiVersionId } } }).then(r => {
      const data = value(r); if (active) { setLayers(data.items); setSelected(data.items[0]?.runId ?? ''); }
    }).catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [api, projectId, aoiVersionId, refresh]);
  const load = async (after = 0) => value(await api.GET('/hotspots/cells', { params: { query: { projectId, runId: selected, cursor: after, limit: 50 } } }));
  useEffect(() => {
    let active = true; setCells([]); setCursor(null); setEvidence('');
    if (selected) load().then(d => { if (active) { setCells(d.items); setCursor(d.nextCursor); } }).catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [projectId, selected]);
  const layer = layers.find(l => l.runId === selected);
  return <section className="heat-layers" aria-label="Exploratory urban-relative persistence">
    <h3>Exploratory urban-relative persistence</h3>
    <button disabled={loading} onClick={() => setRefresh(n => n + 1)}>Refresh persistence evidence</button>
    {loading && <p role="status">Loading published persistence evidence…</p>}
    {error && <p role="alert">{error}</p>}
    {!loading && !layers.length && <p>No published persistence result for this AOI. Local previews are unpublished and are not shown here.</p>}
    {layer && <>
      <label>Published exploratory run<select value={selected} onChange={e => setSelected(e.target.value)}>{layers.map(l => <option key={l.runId} value={l.runId}>{l.runId.slice(0, 8)} · {l.summary.uniqueObservations} observations</option>)}</select></label>
      <p>EXPLORATORY · Urban-relative LST anomaly · Review PENDING · Independent validation NOT_PERFORMED.</p>
      <p>{layer.summary.cellsWithPersistence} cells with persistence of {layer.summary.aoiCells} · {(100 * layer.summary.validPersistenceAreaFraction).toFixed(2)}% valid AOI area · {layer.summary.uniqueObservations} distinct observations · {layer.summary.componentCount} components ({layer.summary.componentCells} cells).</p>
      <p>Weather comparability NOT_ESTABLISHED; matched reference NOT_APPROVED. Five sampled dates do not prove long-term climatological persistence. Operational inference is disabled.</p>
      <p>{layer.summary.referenceDefinition}</p>
      <ul>{layer.summary.scenes.map(s => <li key={`${s.sceneId}:${s.date}`}>{s.date} · {s.sceneId} · {(100 * s.sceneValidFraction).toFixed(2)}% valid scene area</li>)}</ul>
      <details><summary>Accessible persistence cell table</summary><div className="hotspot-table-scroll" role="region" aria-label="Persistence cell values" tabIndex={0}><table><caption>100 m urban-relative anomalies (K), observation counts and date-block intervals</caption><thead><tr><th scope="col">Cell</th><th scope="col">Valid dates</th><th scope="col">Median anomaly (K)</th><th scope="col">Persistence</th><th scope="col">95% interval / missing reason</th></tr></thead><tbody>{cells.map(c => <tr key={c.ordinal}><th scope="row">{c.cell_id}</th><td>{c.valid_dates} ({c.valid_observations} observations)</td><td>{c.median_anomaly_k === null ? 'Unavailable' : c.median_anomaly_k.toFixed(2)}</td><td>{c.persistence === null ? 'Unavailable' : c.persistence.toFixed(2)}</td><td>{c.null_reason ?? c.interval95?.map(v => v.toFixed(2)).join('–')}</td></tr>)}</tbody></table></div>
        {cursor !== null && <button onClick={() => { void load(cursor).then(d => { setCells(d.items); setCursor(d.nextCursor); }).catch(e => setError(e.message)); }}>Next persistence cell page</button>}
      </details>
      <button onClick={() => { void api.GET('/runs/{id}/manifest', { params: { path: { id: selected } } }).then(r => setEvidence(JSON.stringify(value(r), null, 2))).catch(e => setError(e.message)); }}>Persistence source evidence</button>
      {evidence && <details open><summary>Source runs, QA, coverage and limitations</summary><pre tabIndex={0} aria-label="Persistence manifest">{evidence}</pre></details>}
    </>}
  </section>;
}
