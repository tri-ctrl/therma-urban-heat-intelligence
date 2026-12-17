import { HeatProfile } from './HeatProfile';
import { useEffect, useMemo, useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
type Context = components['schemas']['SpatialContext'];
function required<T>(response: { data?: T; error?: { detail?: string } }): T {
  if (!response.data) throw new Error(response.error?.detail ?? 'Spatial context unavailable. Retry the connection.');
  return response.data;
}
export function SpatialContext({ projectId, aoiVersionId, canWrite = false }: { projectId: string; aoiVersionId: string; canWrite?: boolean }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [runs, setRuns] = useState({ hotspot: '', catalogue: '' });
  const [components, setComponents] = useState<{ component_id: string; area_m2: number }[]>([]);
  const [selected, setSelected] = useState('');
  const [buffer, setBuffer] = useState(100);
  const [context, setContext] = useState<Context | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true; setLoading(true); setError(''); setRuns({ hotspot: '', catalogue: '' }); setComponents([]); setSelected(''); setContext(null);
    void Promise.all([
      api.GET('/hotspots/layers', { params: { query: { projectId, aoiVersionId } } }),
      api.GET('/urban-objects/catalogues', { params: { query: { projectId, aoiVersionId } } }),
    ]).then(async ([h, u]) => {
      const hotspot = required(h).items[0]?.runId, catalogue = required(u).items[0]?.runId;
      if (!hotspot || !catalogue) return;
      const result = required(await api.GET('/hotspots', { params: { query: { projectId, runId: hotspot, limit: 100 } } }));
      // Never silently omit components beyond the bounded selection page.
      if (result.nextCursor) throw new Error('More than 100 components: context selection requires a narrower published result.');
      if (active) { setRuns({ hotspot, catalogue }); setComponents(result.items); setSelected(result.items[0]?.component_id ?? ''); }
    }).catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [api, projectId, aoiVersionId, refresh]);
  useEffect(() => {
    let active = true; setContext(null); setError('');
    if (selected && runs.hotspot && runs.catalogue) {
      setLoading(true);
      void api.GET('/spatial-context', { params: { query: { projectId, aoiVersionId, hotspotRunId: runs.hotspot, catalogueRunId: runs.catalogue, componentId: selected, bufferMeters: buffer as 0 | 100 | 300 | 500, purpose: 'RESEARCH' } } })
        .then(r => { const data = required(r); if (active) setContext(data); })
        .catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    }
    return () => { active = false; };
  }, [api, projectId, aoiVersionId, selected, buffer, runs]);
  return <section className="heat-layers" aria-label="Research spatial context">
    <h3>Research spatial context</h3>
    <button disabled={loading} onClick={() => setRefresh(n => n + 1)}>Refresh spatial context</button>
    <p>EXPLORATORY · Review PENDING · Independent validation NOT_PERFORMED. Scientific and operational release disabled.</p>
    {loading && <p role="status">Loading metric context…</p>}
    {error && <p role="alert">{error}</p>}
    {!loading && !selected && !error && <p>Spatial context unavailable: published hotspot components and an urban object catalogue are required.</p>}
    {!!selected && <>
      <label>Context hotspot<select value={selected} onChange={e => setSelected(e.target.value)}>{components.map(c => <option key={c.component_id} value={c.component_id}>{c.component_id.slice(0, 12)} · {c.area_m2.toLocaleString()} m²</option>)}</select></label>
      <label>Context buffer<select value={buffer} onChange={e => setBuffer(Number(e.target.value))}>{[0, 100, 300, 500].map(m => <option key={m} value={m}>{m === 0 ? 'Hotspot intersection' : `${m} m`}</option>)}</select></label>
    </>}
    {context && <>
      <p>{context.objectCount} distinct mapped objects · {(100 * context.coverage.withinRetainedAOIFraction).toFixed(2)}% of requested context within retained AOI. OSM completeness UNKNOWN; outside-AOI context unavailable.</p>
      <p>2026 OSM snapshot is not contemporaneous with 2023 LST. Mapped zero is not confirmed absence or actual occupancy.</p>
      <div className="hotspot-table-scroll" role="region" aria-label="Context category values" tabIndex={0}><table><caption>Clipped context by category; overlapping memberships are not additive</caption><thead><tr><th scope="col">Category</th><th scope="col">Mapped objects</th><th scope="col">Union area (m²)</th><th scope="col">Union path length (m)</th></tr></thead><tbody>{context.categories.map(c => <tr key={c.category}><th scope="row">{c.category}</th><td>{c.objectCount}</td><td>{c.unionAreaM2.toFixed(1)}</td><td>{c.unionLengthM.toFixed(1)}</td></tr>)}</tbody></table></div>
      {!context.objectCount && <p>No mapped objects intersect this covered context. Source completeness remains unknown.</p>}
      <details><summary>Context evidence and limitations</summary><ul>{[...context.limitations, ...context.product.limitations].map((l, i) => <li key={i}>{l}</li>)}</ul><pre tabIndex={0} aria-label="Context provenance">{JSON.stringify(context.product.provenance, null, 2)}</pre></details>
    </>}
    {!!selected && <HeatProfile controlOptions={components} canWrite={canWrite} projectId={projectId} aoiVersionId={aoiVersionId} hotspotRunId={runs.hotspot} catalogueRunId={runs.catalogue} componentId={selected} bufferMeters={buffer} />}
  </section>;
}
