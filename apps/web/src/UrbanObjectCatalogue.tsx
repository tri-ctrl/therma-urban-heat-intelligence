import { useEffect, useMemo, useState } from 'react';
import type { Readable } from 'openapi-typescript-helpers';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
type Catalogue = Readable<components['schemas']['UrbanObjectCatalogue']>;
type UrbanObject = Readable<components['schemas']['UrbanObject']>;
type Category = components['schemas']['UrbanObjectCategory'];
const categories: Category[] = ['BUILDING', 'SCHOOL', 'HOSPITAL', 'BUS_STOP', 'PARK', 'PEDESTRIAN_PATH', 'ROAD', 'OTHER'];
function value<T>(r: { data?: T; error?: { detail?: string } }): T {
  if (!r.data) throw new Error(r.error?.detail ?? 'Urban object catalogue unavailable. Retry the connection.');
  return r.data;
}
export function UrbanObjectCatalogue({ projectId, aoiVersionId }: { projectId: string; aoiVersionId: string }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [catalogues, setCatalogues] = useState<Catalogue[]>([]);
  const [selected, setSelected] = useState('');
  const [objects, setObjects] = useState<UrbanObject[]>([]);
  const [category, setCategory] = useState<Category | ''>('');
  const [cursor, setCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [pageLoading, setPageLoading] = useState(false);
  const [error, setError] = useState('');
  const [evidence, setEvidence] = useState('');
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true; setLoading(true); setError(''); setCatalogues([]); setSelected(''); setCategory(''); setObjects([]); setEvidence('');
    api.GET('/urban-objects/catalogues', { params: { query: { projectId, aoiVersionId } } }).then(r => {
      const data = value(r); if (active) { setCatalogues(data.items); setSelected(data.items[0]?.runId ?? ''); }
    }).catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [api, projectId, aoiVersionId, refresh]);
  const load = async (after?: string) => value(await api.GET('/urban-objects', { params: { query: { projectId, runId: selected, cursor: after, limit: 50, category: category || undefined } } }));
  useEffect(() => {
    let active = true; setObjects([]); setCursor(null); setEvidence(''); setError(''); setPageLoading(false);
    if (selected) {
      setPageLoading(true);
      load().then(d => { if (active) { setObjects(d.items); setCursor(d.nextCursor); } }).catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setPageLoading(false); });
    }
    return () => { active = false; };
  }, [projectId, selected, category]);
  const catalogue = catalogues.find(c => c.runId === selected);
  return <section className="heat-layers" aria-label="Urban object catalogue">
    <h3>Urban object catalogue</h3>
    <button disabled={loading || pageLoading} onClick={() => setRefresh(n => n + 1)}>Refresh urban objects</button>
    {loading && <p role="status">Loading published urban object catalogues…</p>}
    {error && <p role="alert">{error}</p>}
    {!loading && !error && !catalogues.length && <p>No published urban object catalogue for this AOI.</p>}
    {catalogue && <>
      <label>Published object catalogue<select disabled={pageLoading} value={selected} onChange={e => setSelected(e.target.value)}>{catalogues.map(c => <option key={c.runId} value={c.runId}>{c.runId.slice(0, 8)} · {c.summary.snapshotAt}</option>)}</select></label>
      <p>{catalogue.summary.objectCount} mapped objects intersect the approved AOI · Snapshot {catalogue.summary.snapshotAt}.</p>
      <p>Completeness UNKNOWN · Historical alignment unavailable · Review PENDING · Independent validation NOT_PERFORMED.</p>
      <p>Missing OSM objects do not establish confirmed absence. Mapped records do not measure occupancy, canopy or heat exposure. Complete ways can extend outside the AOI.</p>
      <p>{catalogue.summary.attribution} · <a href={catalogue.summary.licenseUrl ?? 'https://www.openstreetmap.org/copyright'}>ODbL-1.0 licence</a></p>
      <details><summary>Source coverage and category counts</summary><p>{catalogue.summary.inputFeatureCount} original features; excluded: {Object.entries(catalogue.summary.excluded).map(([k, v]) => `${k}: ${v}`).join(', ') || 'none'}. Objects may have multiple categories.</p><ul>{Object.entries(catalogue.summary.categoryCounts).map(([k, v]) => <li key={k}>{k}: {v}</li>)}</ul></details>
      <label>Object category<select disabled={pageLoading} value={category} onChange={e => setCategory(e.target.value as Category | '')}><option value="">All mapped categories</option>{categories.map(c => <option key={c} value={c}>{c.replaceAll('_', ' ')}</option>)}</select></label>
      {pageLoading && <p role="status">Loading mapped objects…</p>}
      {!pageLoading && !error && !objects.length && <p>No mapped objects in this catalogue category. Completeness is unknown.</p>}
      {!!objects.length && <details><summary>Accessible urban object table</summary><div className="hotspot-table-scroll" role="region" aria-label="Urban object records" tabIndex={0}><table><caption>Stable OSM identities, tagged categories and original geometry</caption><thead><tr><th scope="col">Source object</th><th scope="col">Categories</th><th scope="col">Geometry and provenance</th></tr></thead><tbody>{objects.map(o => <tr key={o.id}><th scope="row">{o.sourceId}<br />Version {o.sourceVersion}</th><td>{o.categories.join(', ')}</td><td><details><summary>{o.geometry.type} · Source details</summary><p>Stable ID {o.id} · Updated {o.sourceUpdatedAt ?? o.timestampNullReason}</p><pre tabIndex={0} aria-label={`Source record ${o.sourceId}`}>{JSON.stringify(o, null, 2)}</pre></details></td></tr>)}</tbody></table></div></details>}
      {cursor !== null && <button disabled={pageLoading} onClick={() => { setPageLoading(true); void load(cursor).then(d => { setObjects(d.items); setCursor(d.nextCursor); }).catch(e => setError(e.message)).finally(() => setPageLoading(false)); }}>Next urban object page</button>}
      <button onClick={() => { void api.GET('/runs/{id}/manifest', { params: { path: { id: selected } } }).then(r => setEvidence(JSON.stringify(value(r), null, 2))).catch(e => setError(e.message)); }}>Urban object source evidence</button>
      {evidence && <details open><summary>Original source, licence and catalogue method</summary><pre tabIndex={0} aria-label="Urban object manifest">{evidence}</pre></details>}
    </>}
  </section>;
}
