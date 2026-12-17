import { useEffect, useMemo, useState } from 'react';
import type { Map as LibreMap, GeoJSONSource } from 'maplibre-gl';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { useStudy } from './StudyContext';
import { FeatureTable } from './GisPanels';
import { StatusNotice } from './StatusNotice';
import { zoomGeometry } from './useGisMap';
import type { PopulationDataset } from './PopulationContext';
import type { FeatureChoice } from './gis';
import type { components } from './api/generated';
type Comparison = import('openapi-typescript-helpers').Readable<components['schemas']['FacilityComparison']>;
type Item = Comparison['items'][number];
const empty: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] };
const numeric = (v: number | null | undefined, digits = 2) => v == null ? 'Unavailable' : v.toLocaleString(undefined, { maximumFractionDigits: digits });
const percent = (v: number | null | undefined) => v == null ? 'Unavailable' : `${numeric(v * 100)}%`;
export function useFacilityComparison(enabled: boolean, dataset: PopulationDataset | null) {
  const study = useStudy(); const api = useMemo(() => createThermaClient(accessToken), []);
  const [result, setResult] = useState<{ key: string; data: Comparison } | null>(null);
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false); const [revision, setRevision] = useState(0);
  const key = JSON.stringify([enabled, study.projectId, study.aoiVersionId, study.selection.catalogue, study.facilities, study.buffer, study.selection.thermal, study.selection.optical, dataset?.runId, revision]);
  useEffect(() => {
    const c = new AbortController(); setResult(null); setError(''); setBusy(false);
    if (!enabled || !study.facilities.length) return;
    if (study.buffer === 0) { setError('Select a shared facility buffer of 100, 300 or 500 metres.'); return; }
    setBusy(true);
    void api.POST('/facilities/comparisons', { signal: c.signal, body: { projectId: study.projectId, aoiVersionId: study.aoiVersionId, catalogueRunId: study.selection.catalogue, facilityIds: study.facilities.map(f => f.id), thermalRunId: study.selection.thermal || null, opticalRunId: study.selection.optical || null, populationRunId: dataset?.runId ?? null, bufferMeters: study.buffer, purpose: 'RESEARCH' } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Facility comparison unavailable. Retry.');
      if (!c.signal.aborted) setResult({ key, data: r.data });
    }).catch(e => { if (!c.signal.aborted) setError(e.message); }).finally(() => { if (!c.signal.aborted) setBusy(false); });
    return () => c.abort();
  }, [api, key]);
  return { data: result?.key === key ? result.data : null, busy, error, retry: () => setRevision(n => n + 1) };
}
type State = ReturnType<typeof useFacilityComparison>;
export function useFacilityComparisonMap(map: LibreMap | null, data: Comparison | null, activeId: string) {
  useEffect(() => {
    if (!map) return;
    for (const id of ['facility-comparison-requested', 'facility-comparison-supported', 'facility-comparison-markers']) {
      if (!map.getSource(id)) map.addSource(id, { type: 'geojson', data: empty });
      if (!map.getLayer(id)) map.addLayer(id === 'facility-comparison-markers' ? { id, type: 'circle', source: id, paint: { 'circle-radius': ['case', ['get', 'active'], 9, 6], 'circle-color': ['case', ['get', 'active'], '#e7ad57', '#167b79'], 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 } } : { id, type: 'line', source: id, paint: { 'line-color': id.endsWith('requested') ? '#727d83' : '#167b79', 'line-width': 2, ...(id.endsWith('requested') ? { 'line-dasharray': [3, 2] } : {}) } });
      const features = data?.items.flatMap(item => {
        const geometry = id.endsWith('markers') ? item.facility.marker : id.endsWith('requested') ? item.requestedGeometry : item.supportedGeometry;
        return geometry ? [{ type: 'Feature' as const, geometry: geometry as GeoJSON.Geometry, properties: { id: item.facility.id, active: item.facility.id === activeId } }] : [];
      }) ?? [];
      (map.getSource(id) as GeoJSONSource).setData({ type: 'FeatureCollection', features });map.moveLayer(id);
    }
    return () => { for (const id of ['facility-comparison-requested', 'facility-comparison-supported', 'facility-comparison-markers']) (map.getSource(id) as GeoJSONSource | undefined)?.setData(empty); };
  }, [map, data, activeId]);
}
export type FacilitySort = 'name' | 'lst' | 'ndvi' | 'population' | 'density' | 'coverage';
export function sortFacilities(items: readonly Item[], metric: FacilitySort, descending: boolean) {
  const value = (item: Item) => metric === 'name' ? item.facility.name ?? item.facility.source_id : metric === 'lst' ? item.lst.mean : metric === 'ndvi' ? item.ndvi.mean : metric === 'population' ? item.population.estimatedPopulationOnValidSupport : metric === 'density' ? item.population.densityPerKm2ValidSupport : item.population.validCoverageFraction;
  return [...items].sort((a, b) => {
    const x = value(a), y = value(b);
    // Unavailable stays last in both directions; valid zero is sortable data.
    if (x == null || y == null) return x == null && y == null ? 0 : x == null ? 1 : -1;
    return (typeof x === 'string' ? x.localeCompare(String(y)) : x - Number(y)) * (descending ? -1 : 1);
  });
}
export function FacilityComparisonPanel({ map, dataset, choice, choose, category, onCategory, state }: { map: LibreMap | null; dataset: PopulationDataset | null; choice: FeatureChoice | null; choose: (value: FeatureChoice) => void; category: string; onCategory: (value: string) => void; state: State }) {
  const study = useStudy(); const s = study.selection;
  const [sort, setSort] = useState<FacilitySort>('name'); const [descending, setDescending] = useState(false);
  const { data, busy, error } = state;
  const selectSource = (key: 'thermal' | 'optical', label: string, items: { runId: string; summary: Record<string, unknown> }[] | undefined) => <label>{label}<select value={s[key]} onChange={e => study.select({ [key]: e.target.value })}><option value="">No source selected</option>{s[key] && !items?.some(i => i.runId === s[key]) && <option value={s[key]}>Unavailable saved source</option>}{items?.map(i => <option key={i.runId} value={i.runId}>{String(i.summary.sourceAcquiredAt ?? i.runId)}</option>)}</select></label>;
  function fit() {
    const coordinates: GeoJSON.Position[] = [];
    function visit(value: unknown) { if (Array.isArray(value)) { if (typeof value[0] === 'number') coordinates.push(value as GeoJSON.Position); else value.forEach(visit); } }
    data?.items.forEach(i => { if ('coordinates' in i.requestedGeometry) visit(i.requestedGeometry.coordinates); });
    zoomGeometry(map, { type: 'MultiPoint', coordinates });
  }
  const selectedChoice = choice?.kind === 'urban' && choice.runId === s.catalogue ? choice : null;
  const rows = sortFacilities(data?.items ?? [], sort, descending);
  return <section aria-label="Facility comparison" className="facility-comparison gis-feature">
    <h3>Facility comparison</h3><p>Descriptive local research · {study.facilities.length}/5 selected · review PENDING · validation NOT_PERFORMED.</p>
    <FeatureTable projectId={study.projectId} aoiVersionId={study.aoiVersionId} runs={{ urban: s.catalogue }} choose={choose} selected={choice} category={category} onCategory={onCategory} comparison={{ ids: study.facilities.map(f => f.id), add: id => study.addFacility({ id, runId: s.catalogue }), remove: study.removeFacility, map }} />
    {selectedChoice && <button disabled={study.facilities.some(f => f.id === selectedChoice.id) || study.facilities.length >= 5} onClick={() => study.addFacility({ id: selectedChoice.id, runId: selectedChoice.runId })}>Add inspected facility to comparison</button>}
    <div className="gis-row"><button disabled={!data?.items.length} onClick={fit}>Fit selected facilities</button><button disabled={!study.facilities.length} onClick={study.clearFacilities}>Clear comparison</button></div>
    <div className="facility-selected" aria-label="Selected facilities">{study.facilities.map((f, index) => {
      const item = data?.items.find(i => i.facility.id === f.id);
      return <div className="gis-row" key={f.id}><button aria-pressed={choice?.id === f.id} onClick={() => choose({ kind: 'urban', runId: f.runId, id: f.id })}>{index + 1}. {item?.facility.name ?? item?.facility.source_id ?? f.id}</button><button aria-label={`Remove selected facility ${index + 1}`} onClick={() => study.removeFacility(f.id)}>Remove</button></div>;
    })}</div>
    <h4>Shared comparison parameters</h4>
    <label>Comparison buffer<select value={study.buffer || 100} onChange={e => study.setBuffer(Number(e.target.value) as 100 | 300 | 500)}>{[100, 300, 500].map(r => <option key={r} value={r}>{r} m</option>)}</select></label>
    {selectSource('thermal', 'Comparison LST observation', study.snapshot?.thermal)}{selectSource('optical', 'Comparison NDVI observation', study.snapshot?.vegetation)}
    <p>Population: {dataset ? `WorldPop ${dataset.product.referenceYear} · ${dataset.runId.slice(0, 8)}` : 'Unavailable · no population source selected'}. Change the shared population source in Layers.</p>
    {busy && <StatusNotice kind="loading" title="Comparing selected facilities">Calculating the same sources and radius sequentially. Previous results are cleared.</StatusNotice>}
    {error && <StatusNotice kind="error" title="Facility comparison unavailable">{error}<button onClick={state.retry}>Retry facility comparison</button></StatusNotice>}
    {!study.facilities.length && <StatusNotice kind="empty" title="Select up to five facilities">Inspect a facility on the map or add one from the retained inventory.</StatusNotice>}
    {data && <>
      <p>Requested buffers: dashed grey · authorized AOI support: teal · active facility: amber. Areas use {data.areaCrs}; buffers use {data.bufferCrs}.</p>
      <label>Descriptive sort<select value={sort} onChange={e => setSort(e.target.value as FacilitySort)}>{[['name', 'Source name / identity'], ['lst', 'Mean observed LST · °C'], ['ndvi', 'Mean NDVI · unitless'], ['population', 'Residential estimate on valid support'], ['density', 'Density on valid support · persons/km²'], ['coverage', 'Valid population coverage']].map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><label><input type="checkbox" checked={descending} onChange={e => setDescending(e.target.checked)} />Descending values</label>
      <div className="facility-table-scroll" role="region" aria-label="Scrollable descriptive comparison" tabIndex={0}><table className="facility-table"><caption>Individual supported indicators · no combined score</caption><thead><tr><th>Facility</th><th>Observed LST · °C</th><th>NDVI</th><th>Vegetation & parks</th><th>Residential estimate</th><th>Coverage & area</th></tr></thead><tbody>{rows.map(item => <tr key={item.facility.id} aria-selected={choice?.id === item.facility.id}>
        <th scope="row"><button onClick={() => choose({ kind: 'urban', runId: s.catalogue, id: item.facility.id })}>{item.facility.name ?? item.facility.source_id}</button><small>{item.facility.categories.join(', ')}{item.facility.name == null && ' · Source name unavailable'}</small><button onClick={() => { choose({ kind: 'urban', runId: s.catalogue, id: item.facility.id }); zoomGeometry(map, item.requestedGeometry as GeoJSON.Geometry); }}>Zoom</button></th>
        <td>{numeric(item.lst.mean)}<small>Min {numeric(item.lst.minimum)} · max {numeric(item.lst.maximum)}<br />Valid {percent(item.lst.validCoverageFraction)}<br />{item.lst.nullReason ?? item.lst.status}</small></td>
        <td>{numeric(item.ndvi.mean, 3)}<small>Valid {percent(item.ndvi.validCoverageFraction)}<br />{item.ndvi.nullReason ?? item.ndvi.status}</small></td>
        <td>{percent(item.vegetation?.mappedVegetationRatio)} mapped<small>{numeric(item.vegetation?.mappedVegetationAreaM2,0)} m² union<br />Parks {numeric(item.vegetation?.parkUnionAreaM2,0)} m² / {numeric(item.vegetation?.parkRecordCount,0)} records<br />Historical 2021 vegetation {numeric(item.historicalLandCover?.vegetationAreaEstimateM2,0)} m² estimate · classified support {percent(item.historicalLandCover?.validCoverageFraction)}<br />Completeness UNKNOWN · canopy unavailable<br />{item.vegetation?.nullReason}</small></td>
        <td>{numeric(item.population.estimatedPopulationOnValidSupport, 1)}<small>Estimated persons on valid support<br />{numeric(item.population.densityPerKm2ValidSupport, 1)} persons/km² of valid support<br />Whole buffer: {numeric(item.population.residentialPopulationProxy, 1)}<br />{item.population.nullReason ?? item.population.status}</small></td>
        <td>{item.status}<small>{item.nullReason}<br />AOI {percent(item.aoiCoverageFraction)}<br />Population {percent(item.population.validCoverageFraction)} of AOI support<br />Joint LST/population {percent(item.population.thermalOverlap?.jointCoverageFraction)} of AOI support<br />Requested {numeric(item.requestedAreaM2, 0)} m²<br />AOI-supported {numeric(item.supportedAreaM2, 0)} m²<br />Population-valid {numeric(item.population.validAreaM2, 0)} m²</small></td>
      </tr>)}</tbody></table></div>
      {data.items.some(i => i.status !== 'AVAILABLE' || i.lst.status !== 'AVAILABLE' || i.ndvi.status !== 'AVAILABLE' || i.population.status !== 'AVAILABLE') && <StatusNotice kind="partial" title="Partial or unavailable comparison support">Each value describes its own valid support. AOI clipping, NoData and missing sources are disclosed per facility; unavailable values are never zero. Whole-buffer population stays unavailable when support is incomplete.</StatusNotice>}
      {data.overlaps.length > 0 && <StatusNotice kind="partial" title="Overlapping facility buffers">{data.overlaps.length} overlapping pairs. Do not sum population across these buffers as independent areas.<details><summary>Overlap areas and facility identities</summary>{data.overlaps.map(p => <p key={`${p.firstId}:${p.secondId}`}>{p.firstId} / {p.secondId}: {numeric(p.requestedOverlapAreaM2, 0)} m² requested; {numeric(p.supportedOverlapAreaM2, 0)} m² within AOI.</p>)}</details></StatusNotice>}
      <details><summary>Comparison sources, dates & limitations</summary><ul>{data.limitations.map(l => <li key={l}>{l}</li>)}</ul><p>{dataset?.product.attribution}</p><p>LST is OBSERVED surface temperature; NDVI is OBSERVED unitless vegetation context; population is MODELLED residential population. Source reference years and acquisition dates are independent.</p><pre tabIndex={0}>{JSON.stringify({ parameters: data.parameters, sources: data.sources, facilities: data.items.map(i => i.facility) }, null, 2)}</pre></details>
      <p>Population values and assets cannot be exported. Comparison downloads, printable views and generated snapshots are unavailable. Source metadata-only export remains in the population view.</p>
    </>}
  </section>;
}
