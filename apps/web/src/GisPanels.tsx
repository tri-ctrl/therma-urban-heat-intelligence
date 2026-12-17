import { useEffect, useMemo, useRef, useState } from 'react';
import { createThermaClient } from './api/client';
import { accessToken, identity } from './identity';
import { categories, moveLayer, type Basemap, type FeatureChoice, type GisKind, type LayerSetting } from './gis';
import type { components } from './api/generated';
import type { Map as LibreMap } from 'maplibre-gl';
type FeaturePage = import('openapi-typescript-helpers').Readable<components['schemas']['GisFeaturePage']>;
type Geometry = components['schemas']['UrbanObjectGeometry'];
const failure = (e: unknown) => e instanceof Error ? e.message : 'Selected data unavailable. Retry.';
function sourceDates(summary: Record<string, unknown> | undefined) {
  const timestamp = summary?.sourceAcquiredAt ?? summary?.snapshotAt;
  if (typeof timestamp === 'string') return timestamp;
  if (Array.isArray(summary?.scenes)) return summary.scenes.map(scene => scene && typeof scene === 'object' && 'date' in scene ? String(scene.date) : 'Timestamp unavailable').join(', ');
  return 'Unavailable: timestamp metadata missing; see source evidence';
}
export function GisLayers({ layers, change, available, basemaps, basemap, chooseBasemap, search, zoom, sourceInfo, readEvidence }: {
  layers: LayerSetting[]; change: (layers: LayerSetting[]) => void; available: (layer: LayerSetting) => boolean;
  basemaps: Basemap[]; basemap: string; chooseBasemap: (id: string) => void; search: string; zoom: (layer: LayerSetting) => void;
  sourceInfo?: (layer: LayerSetting) => unknown; readEvidence?: (runId: string) => void;
}) {
  const [group, setGroup] = useState('');
  return <><label>Basemap<select value={basemap} onChange={e => chooseBasemap(e.target.value)}>
    {!basemaps.some(b => b.id === basemap) && <option value={basemap}>Unavailable saved basemap · local fallback active</option>}
    {basemaps.map(b => <option key={b.id} value={b.id}>{b.name}</option>)}</select></label>
    <p className="gis-attribution">{basemaps.find(b => b.id === basemap)?.attribution ?? 'THERMA local fallback'}<br />Street/imagery appear only when licensed sources and network access are configured.</p>
    <label>Layer group<select value={group} onChange={e => setGroup(e.target.value)}><option value="">All groups</option>{[...new Set(layers.map(l => l.group))].map(g => <option key={g}>{g}</option>)}</select></label>
    <ol className="gis-layer-list" aria-label="Analytical layer ordering">{layers.filter(l => (!group || l.group === group) && l.title.toLowerCase().includes(search.toLowerCase())).map(l => <li key={l.id}>
      <label className="study-layer"><input type="checkbox" checked={l.visible && available(l)} disabled={!available(l)} onChange={e => change(layers.map(item => item.id === l.id ? { ...item, visible: e.target.checked } : item))} />{l.title}</label>
      {!available(l) && <p>Unavailable: select an exact source or supported geometry.</p>}
      <details><summary>{l.group} · legend & controls</summary><p>{l.legend}</p>
        {l.id === 'cover' && <p>Dominant 2021 class: green10 tree cover; tan20 shrubland; light green30 grassland; gold40 cropland; brick50 built-up; sand60 bare/sparse; white70 snow/ice; blue80 water; teal90 wetland/95 mangroves; pale green100 moss/lichen; grey missing. Fractions and QA remain in the inspector.</p>}
        {l.id === 'persistence' && <p>Sand0 → rust1; grey means unavailable, never zero.</p>}
        <label>{l.title} opacity<input type="range" min="0" max="1" step=".05" value={l.opacity} onChange={e => change(layers.map(item => item.id === l.id ? { ...item, opacity: Number(e.target.value) } : item))} /></label>
        <div className="gis-row"><button aria-label={`Move ${l.title} up`} disabled={layers[0].id === l.id} onClick={() => change(moveLayer(layers, l.id, -1))}>↑</button><button aria-label={`Move ${l.title} down`} disabled={layers.at(-1)?.id === l.id} onClick={() => change(moveLayer(layers, l.id, 1))}>↓</button><button disabled={!available(l)} onClick={() => zoom(l)}>Zoom to layer</button></div>
        <p>Exact sources and observation dates are shown above. Urban tiles: zoom ≥13, maximum2,000features/tile; zoom in for dense areas. Technical metadata is in Expert.</p>
        {sourceInfo && <details><summary>Expert · exact layer source</summary><pre tabIndex={0}>{JSON.stringify(sourceInfo(l), null, 2)}</pre>{readEvidence && typeof (sourceInfo(l) as { runId?: unknown })?.runId === 'string' && <button onClick={() => readEvidence((sourceInfo(l) as { runId: string }).runId)}>Read authorized publication evidence</button>}</details>}
      </details></li>)}</ol></>;
}
export function BasemapAdmin({ projectId, refresh }: { projectId: string; refresh: () => void }) {
  const api = useMemo(() => createThermaClient(accessToken), []); const [text, setText] = useState(''); const [message, setMessage] = useState('');
  if (!identity.hasRealmRole('admin')) return null;
  return <details><summary>Administrator · configured basemaps</summary><p>Licensed same-origin /basemaps/ tile URLs or allowlisted HTTPS hosts only. WMS/WMTS must use compatible XYZ templates. No secrets. External access also requires the hosting CSP; current local policy is same-origin.</p>
    <label>Basemap configuration JSON<textarea rows={8} maxLength={65536} value={text} onChange={e => setText(e.target.value)} /></label><button onClick={() => void (async () => {
      try { const config = JSON.parse(text) as Basemap; const r = await api.PUT('/gis/basemaps/{id}', { params: { path: { id: config.id }, query: { projectId } }, body: config }); if (!r.data) throw new Error(r.error?.detail ?? 'Basemap configuration rejected.'); setMessage('Configuration saved.'); refresh(); } catch (e) { setMessage(failure(e)); }
    })()}>Save authorized configuration</button><p role="status">{message}</p></details>;
}
export function FeatureInspector({ projectId, aoiVersionId, choice, onGeometry, morphology = false }: {
  projectId: string; aoiVersionId: string; choice: FeatureChoice | null; onGeometry: (geometry: Geometry | null) => void; morphology?: boolean;
}) {
  const api = useMemo(() => createThermaClient(accessToken), []); const [data, setData] = useState<FeaturePage | null>(null); const [error, setError] = useState(''); const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController(); setData(null); setError(''); onGeometry(null);
    if (choice) void api.GET('/gis/features', { signal: controller.signal, params: { query: { projectId, aoiVersionId, ...choice, kind: morphology && choice.kind === 'urban' ? 'building' : choice.kind, limit: 1 } } }).then(async response => {
      let r = response;
      if (morphology && choice.kind === 'urban' && r.data?.items.length === 0 && !controller.signal.aborted) r = await api.GET('/gis/features', { signal: controller.signal, params: { query: { projectId, aoiVersionId, ...choice, limit: 1 } } });
      if (!r.data) throw new Error(r.error?.detail ?? 'Selected feature unavailable.');
      if (!r.data.items.length) throw new Error('Selected feature is stale or unavailable in this exact publication.');
      if (!controller.signal.aborted) { setData(r.data); onGeometry(r.data.items[0].geometry as Geometry); }
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)); });
    return () => controller.abort();
  }, [api, projectId, aoiVersionId, choice?.kind, choice?.runId, choice?.id, revision, onGeometry, morphology]);
  if (!choice) return null;
  const row = data?.items[0];
  return <section aria-label="Authoritative feature inspector" className="gis-feature"><h4>{choice.kind === 'urban' ? 'Mapped urban object' : choice.kind === 'hotspot' ? 'Hotspot component' : 'Analytical cell'}</h4>
    {error ? <p role="alert">{error}<button onClick={() => setRevision(n => n + 1)}>Retry feature</button></p> : !row ? <p role="status">Loading exact feature…</p> : <>
      {morphology && row.height_class === undefined && <p>Selected mapped context object has no eligible building footprint. Its original identity and geometry remain available for geographic context; no building height or area is inferred.</p>}
      <dl><dt>Feature ID</dt><dd>{row.id}</dd>{row.height_class !== undefined && <><dt>Building name / category</dt><dd>{row.tags && typeof row.tags === 'object' ? `${'name' in row.tags ? row.tags.name : 'Name unknown'} · ${'building' in row.tags ? row.tags.building : 'Category unknown'}` : 'Unknown'}</dd><dt>Footprint area · EPSG6933</dt><dd>{row.footprint_area_m2 == null ? 'Unknown' : row.footprint_area_m2.toLocaleString('en', { maximumFractionDigits: 1 })} m² · full source footprint</dd><dt>Source height</dt><dd>{row.height_m == null ? `Unknown · ${row.height_null_reason}` : `${row.height_m} m above local ground`} · {row.height_class}</dd><dt>Building levels</dt><dd>{row.levels ?? 'Unknown'} · no conversion to metres</dd><dt>3D eligibility</dt><dd>{row.extrudable ? `Source base ${row.base_m} m; top ${row.height_m} m` : `Footprint only · ${row.extrusion_null_reason}`}</dd><dt>Height quality</dt><dd>Source-reported; method, accuracy, terrain and geodetic vertical datum unknown. Not independently validated.</dd></>}<dt>Geometry · WGS84</dt><dd>{row.geometry.type} · coordinates in Expert</dd>
        {'value' in row && <><dt>{choice.kind === 'thermal' ? 'Observed LST' : 'Observed NDVI'}</dt><dd>{row.value == null ? `Unavailable: ${row.null_reason}` : String(row.value)} · {data?.unit}</dd></>}
        {'valid_fraction' in row && <><dt>Valid support fraction</dt><dd>{String(row.valid_fraction)}</dd></>}
        {'source_id' in row && <><dt>OSM source</dt><dd>{String(row.source_id)}</dd><dt>Categories</dt><dd>{JSON.stringify(row.categories)}</dd><dt>Source update</dt><dd>{row.source_updated_at ? String(row.source_updated_at) : `Unavailable: ${row.timestamp_null_reason}`}</dd></>}
        {'persistence' in row && <><dt>Sampled-date persistence</dt><dd>{row.persistence == null ? `Unavailable: ${row.null_reason}` : String(row.persistence)}</dd><dt>Valid dates</dt><dd>{String(row.valid_dates)}</dd></>}
        {'class_fractions' in row && <><dt>WorldCover 2021 historical class fractions</dt><dd>{row.class_fractions ? JSON.stringify(row.class_fractions) : `Unavailable: ${row.null_reason}`}</dd></>}
        {'area_m2' in row && <><dt>Footprint area · m²</dt><dd>{String(row.area_m2)}</dd></>}
        <dt>Acquisition / source dates</dt><dd>{sourceDates(data?.sourceSummary)}</dd>
        <dt>Scientific status</dt><dd>{data?.evidenceClass} · EXPLORATORY · review PENDING</dd></dl>
      <p>No independent validation. Current mapped objects do not establish historical occupancy. LST is not air temperature or UTCI.</p>
      <details><summary>Expert · coordinates, QA & provenance</summary><pre tabIndex={0}>{JSON.stringify(data, null, 2)}</pre></details>
    </>}
  </section>;
}
export function FeatureTable({ projectId, aoiVersionId, runs, choose, selected, category, onCategory, comparison, openRequest = 0 }: {
  projectId: string; aoiVersionId: string; runs: Partial<Record<GisKind, string>>; choose: (choice: FeatureChoice) => void; selected: FeatureChoice | null;
  category: string; onCategory: (category: string) => void;
  openRequest?: number;
  comparison?: { ids: string[]; add: (id: string) => void; remove: (id: string) => void; map: LibreMap | null };
}) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [kind, setKind] = useState<GisKind>('urban'); const [search, setSearch] = useState(''); const [cursor, setCursor] = useState('');
  const [data, setData] = useState<FeaturePage | null>(null); const [error, setError] = useState(''); const [revision, setRevision] = useState(0);
  const [opened, setOpened] = useState(!!comparison);
  const table = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    if (!openRequest || !table.current) return;
    setKind('urban'); setSearch(''); setArea('study'); setCursor('');
    table.current.open = true; setOpened(true);
    table.current.scrollIntoView({ block: 'nearest' });
  }, [openRequest]);
  const [area, setArea] = useState('study'); const [bounds, setBounds] = useState('');
  const runId = runs[kind];
  useEffect(() => { setCursor(''); }, [kind, search, category, runId, bounds, area]);
  useEffect(() => {
    const controller = new AbortController(); setData(null); setError('');
    if (runId && opened && (area !== 'map' || bounds)) void api.GET('/gis/features', { signal: controller.signal, params: { query: { projectId, aoiVersionId, runId, kind, search, category, cursor, limit: 25, withinStudy: !!comparison, bounds: area === 'map' ? bounds : undefined } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Feature table unavailable.'); if (!controller.signal.aborted) setData(r.data);
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)); });
    return () => controller.abort();
  }, [api, projectId, aoiVersionId, runId, kind, search, category, cursor, revision, opened, area, bounds, !!comparison]);
  function captureBounds() { const b = comparison?.map?.getBounds(); if (b) setBounds([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()].map(v => v.toFixed(6)).join(',')); }
  return <details ref={table} className="gis-table" open={comparison ? true : undefined} onToggle={e => setOpened(e.currentTarget.open)}><summary>{comparison ? 'Discover facilities' : 'Browse features · accessible map alternative'}</summary>{!comparison && <label>Feature layer<select value={kind} onChange={e => setKind(e.target.value as GisKind)}>{(['urban', 'thermal', 'optical', 'persistence', 'cover'] as GisKind[]).map(k => <option key={k}>{k}</option>)}</select></label>}
    <label>{comparison ? 'Facility name or source search' : 'Object or cell search'}<input type="search" maxLength={100} value={search} onChange={e => setSearch(e.target.value)} /></label>
    {comparison && <><label>Facility geographic area<select value={area} onChange={e => { setArea(e.target.value); if (e.target.value === 'map') captureBounds(); }}><option value="study">Authorized study AOI</option><option value="map">Current map area within AOI</option></select></label>{area === 'map' && <button disabled={!comparison.map} onClick={captureBounds}>Update facility map area</button>}<p>Retained inventory only; missing names and attributes remain unknown. Search includes available source names and tags.</p></>}
    {kind === 'urban' && <label>Table facility category<select value={category} onChange={e => onCategory(e.target.value)}>{categories.map(c => <option key={c} value={c}>{c || 'All mapped categories'}</option>)}</select></label>}
    {!runId ? <p>No selected publication.</p> : error ? <p role="alert">{error}<button onClick={() => setRevision(n => n + 1)}>Retry table</button></p> : !data ? <p role="status">Loading bounded feature page…</p> : <>
      {!data.items.length && <p>No mapped matches in this publication. Completeness is unknown.</p>}
      <div className="study-feature-list">{data.items.map(row => <div key={row.id} className={comparison ? 'facility-discovery-row' : undefined}><button aria-pressed={selected?.kind === kind && selected.id === row.id} onClick={() => choose({ kind, runId: runId!, id: row.id })}>{comparison && row.tags && typeof row.tags === 'object' && 'name' in row.tags && typeof row.tags.name === 'string' ? row.tags.name : String(row.source_id ?? row.id)}<small>{comparison ? `${String(row.source_id)} · ${JSON.stringify(row.categories)}${row.tags && typeof row.tags === 'object' && 'name' in row.tags ? '' : ' · Source name unavailable'}` : 'value' in row ? `${row.value ?? row.null_reason} · ${data.unit}` : row.geometry.type}</small></button>{comparison && <button aria-label={`${comparison.ids.includes(row.id) ? 'Remove' : 'Add'} ${String(row.source_id)} ${comparison.ids.includes(row.id) ? 'from' : 'to'} comparison`} disabled={!comparison.ids.includes(row.id) && comparison.ids.length >= 5} onClick={() => comparison.ids.includes(row.id) ? comparison.remove(row.id) : comparison.add(row.id)}>{comparison.ids.includes(row.id) ? 'Remove' : 'Add'}</button>}</div>)}</div>
      <div className="gis-row"><button disabled={!cursor} onClick={() => setCursor('')}>First page</button><button disabled={!data.nextCursor} onClick={() => setCursor(data.nextCursor!)}>Next feature page</button></div></>}
  </details>;
}
