import { useEffect, useMemo, useRef, useState } from 'react';
import type { GeoJSONSource, Map as LibreMap, LayerSpecification, ExpressionSpecification } from 'maplibre-gl';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { useStudy } from './StudyContext';
import { StatusNotice } from './StatusNotice';
import { zoomGeometry, type MapGeometry } from './useGisMap';
import type { FeatureChoice, LayerSetting } from './gis';
import type { components } from './api/generated';
export type MorphologyResult = import('openapi-typescript-helpers').Readable<components['schemas']['MorphologyResult']>;
export type MorphologySupport = 'aoi' | 'polygon' | 'object' | 'context';
const empty: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] };
const format = (v: number | null | undefined, digits = 1) => v == null ? 'Unknown' : v.toLocaleString('en', { maximumFractionDigits: digits });
const percent = (v: number | null | undefined) => v == null ? 'Unknown' : `${format(v * 100, 2)}%`;
export const heightColor: ExpressionSpecification = ['interpolate', ['linear'], ['get', 'height_m'], 0, '#d9eddf', 25, '#91bbaa', 100, '#397c86', 200, '#40558b', 300, '#4c2c6e'];
export const supportedExtrusion: ExpressionSpecification = ['all', ['==', ['get', 'extrudable'], true], ['>', ['get', 'height_m'], 0]];
export function useMorphology(enabled: boolean, choice: FeatureChoice | null, temporary: MapGeometry, populationRunId: string) {
  const study = useStudy(), s = study.selection;
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [support, setSupport] = useState<MorphologySupport>('aoi');
  const [includePopulation, setIncludePopulation] = useState(false);
  const [revision, setRevision] = useState(0);
  const body: components['schemas']['MorphologyQuery'] = { projectId: study.projectId, aoiVersionId: study.aoiVersionId, catalogueRunId: s.catalogue, bufferMeters: study.buffer, thermalRunId: s.thermal || null, opticalRunId: s.optical || null, populationRunId: includePopulation ? populationRunId || null : null, purpose: 'RESEARCH' };
  let invalid = '';
  if (support === 'polygon') { if (temporary?.type === 'Polygon') body.geometry = temporary as components['schemas']['Geometry']; else invalid = 'Draw or enter a polygon using Spatial query & metric measurement in Layers.'; }
  if (support === 'object') { if (choice?.kind === 'urban' && choice.runId === s.catalogue) body.objectId = choice.id; else invalid = 'Select a mapped building or facility in the current catalogue. Buffer point or line objects with100/300/500m.'; }
  if (support === 'context') { if (s.component && s.hotspot) { body.componentId = s.component; body.hotspotRunId = s.hotspot; } else invalid = 'Select a published hotspot for geographic context; no persistence-based thermal inference is calculated.'; }
  const key = JSON.stringify([enabled, body, revision, invalid]);
  const [state, setState] = useState<{ key: string; data: MorphologyResult | null; busy: boolean; error: string }>({ key: '', data: null, busy: false, error: '' });
  useEffect(() => {
    const c = new AbortController();
    setState({ key, data: null, busy: false, error: invalid });
    if (!enabled || !s.catalogue || invalid) return () => c.abort();
    setState({ key, data: null, busy: true, error: '' });
    void api.POST('/gis/morphology', { signal: c.signal, body }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Building morphology unavailable. Retry.');
      if (!c.signal.aborted) setState({ key, data: r.data, busy: false, error: '' });
    }).catch(e => { if (!c.signal.aborted) setState({ key, data: null, busy: false, error: e.message }); });
    return () => c.abort();
  }, [api, key]);
  return { ...(state.key === key ? state : { data: null, busy: enabled && !!s.catalogue && !invalid, error: invalid }), support, setSupport, includePopulation, setIncludePopulation, retry: () => setRevision(n => n + 1) };
}
export function useMorphologyMap(map: LibreMap | null, projectId: string, aoiVersionId: string, runId: string, layers: LayerSetting[], data: MorphologyResult | null, threeD: boolean) {
  const layerKey = JSON.stringify(layers);
  useEffect(() => {
    if (!map) return;
    for (const id of ['building-footprints', 'building-outline', 'building-availability', 'building-heights', 'building-extrusion', 'building-height-unknown']) if (map.getLayer(id)) map.removeLayer(id);
    if (map.getSource('morphology-buildings')) map.removeSource('morphology-buildings');
    if (!runId) return;
    const query = new URLSearchParams({ projectId, aoiVersionId, runId });
    map.addSource('morphology-buildings', { type: 'vector', tiles: [`${window.location.origin}/api/v1/gis/tiles/building/{z}/{x}/{y}?${query}`], minzoom: 13, maxzoom: 18, attribution: '© OpenStreetMap contributors / ODbL · completeness UNKNOWN' });
    const common = { source: 'morphology-buildings', 'source-layer': 'features', layout: { visibility: 'none' as const } };
    const definitions: LayerSpecification[] = [
      { ...common, id: 'building-footprints', type: 'fill', paint: { 'fill-color': '#65998f', 'fill-opacity': .6 } },
      { ...common, id: 'building-outline', type: 'line', paint: { 'line-color': '#235c59', 'line-width': 1 } },
      { ...common, id: 'building-availability', type: 'fill', paint: { 'fill-color': ['case', ['has', 'height_m'], '#146f68', '#b9b8b1'], 'fill-opacity': .8 } },
      { ...common, id: 'building-heights', type: 'fill', filter: ['has', 'height_m'], paint: { 'fill-color': heightColor, 'fill-opacity': .8 } },
      { ...common, id: 'building-height-unknown', type: 'fill', filter: ['!', ['==', ['get', 'extrudable'], true]], paint: { 'fill-color': '#b9b8b1', 'fill-opacity': .7 } },
      { ...common, id: 'building-extrusion', type: 'fill-extrusion', filter: supportedExtrusion, paint: { 'fill-extrusion-color': heightColor, 'fill-extrusion-height': ['get', 'height_m'], 'fill-extrusion-base': ['get', 'base_m'], 'fill-extrusion-opacity': .85 } },
    ];
    definitions.forEach(layer => map.addLayer(layer));
    if (!map.getSource('building-density')) { map.addSource('building-density', { type: 'geojson', data: empty }); map.addLayer({ id: 'building-density', type: 'fill', source: 'building-density', layout: { visibility: 'none' }, paint: { 'fill-color': ['interpolate', ['linear'], ['get', 'density'], 0, '#edf3e9', 50, '#c8d5ad', 200, '#75a79a', 500, '#275d74'], 'fill-opacity': .6 } }, 'building-footprints'); }
    for (const id of ['morphology-requested', 'morphology-supported']) if (!map.getSource(id)) { map.addSource(id, { type: 'geojson', data: empty }); map.addLayer({ id, type: 'line', source: id, paint: { 'line-width': 2, 'line-color': id === 'morphology-supported' ? '#176b82' : '#577eaa', ...(id === 'morphology-requested' ? { 'line-dasharray': [3, 2] } : {}) } }); }
    for (const id of ['gis-selected', 'gis-selected-point', 'gis-hover', 'gis-hover-point']) if (map.getLayer(id)) map.moveLayer(id);
  }, [map, projectId, aoiVersionId, runId]);
  useEffect(() => {
    (map?.getSource('building-density') as GeoJSONSource | undefined)?.setData(data?.densityGrid as GeoJSON.FeatureCollection ?? empty);
    for (const [id, geometry] of [['morphology-requested', data?.requestedGeometry], ['morphology-supported', data?.supportedGeometry]] as const) (map?.getSource(id) as GeoJSONSource | undefined)?.setData(geometry ? { type: 'FeatureCollection', features: [{ type: 'Feature', properties: {}, geometry: geometry as GeoJSON.Geometry }] } : empty);
  }, [map, data, runId]);
  useEffect(() => {
    if (!map) return;
    for (const id of ['building-footprints', 'building-outline', 'building-availability', 'building-heights', 'building-height-unknown', 'building-extrusion', 'building-density', 'morphology-requested', 'morphology-supported']) {
      if (!map.getLayer(id)) continue;
      const setting = layers.find(l => l.id === (id.startsWith('morphology-') ? 'context' : id === 'building-outline' ? 'building-footprints' : ['building-extrusion', 'building-height-unknown'].includes(id) ? 'building-heights' : id));
      const visible = !!runId && !!setting?.visible && (id !== 'building-extrusion' || threeD) && (id !== 'building-heights' || !threeD) && (!['building-density', 'morphology-requested', 'morphology-supported'].includes(id) || !!data);
      map.setLayoutProperty(id, 'visibility', visible ? 'visible' : 'none');
      map.setPaintProperty(id, id === 'building-extrusion' ? 'fill-extrusion-opacity' : id === 'building-outline' || id.startsWith('morphology-') ? 'line-opacity' : 'fill-opacity', setting?.opacity ?? .7);
    }
  }, [map, runId, layerKey, threeD, data]);
}
export function MorphologyCamera({ map, geometry, threeD, setThreeD, proposal = false }: { map: LibreMap | null; geometry: MapGeometry; threeD: boolean;
  setThreeD: (value: boolean) => void; proposal?: boolean }) {
  const [pitch, setPitch] = useState(0), [bearing, setBearing] = useState(0);
  useEffect(() => { if (!map) return; const changed = () => { setPitch(Math.round(map.getPitch())); setBearing(Math.round(map.getBearing())); }; changed(); map.on('moveend', changed); return () => { map.off('moveend', changed); }; }, [map]);
  return <><button aria-pressed={!threeD} onClick={() => { setThreeD(false); map?.easeTo({ pitch: 0, duration: 0 }); }}>2D</button><button aria-pressed={threeD} onClick={() => { setThreeD(true); map?.easeTo({ pitch: 50, duration: 0 }); }}>3D</button>
    <details className="morphology-camera"><summary>Camera</summary><label>Map pitch · {pitch}°<input aria-label="Map pitch" type="range" min="0" max="60" value={pitch} onChange={e => map?.easeTo({ pitch: Number(e.target.value), duration: 0 })} /></label><label>Map rotation · {bearing}°<input aria-label="Map rotation" type="range" min="-180" max="180" value={bearing} onChange={e => map?.easeTo({ bearing: Number(e.target.value), duration: 0 })} /></label><button onClick={() => { setThreeD(false); map?.jumpTo({ pitch: 0, bearing: 0 }); zoomGeometry(map, geometry); }}>Reset camera</button><p>{proposal ? 'Proposal 3D shows the assumed elevated plane on the flat reference. Display thickness is schematic.' : 'Flat local-ground reference. 3D uses supported source heights. Unknown heights remain footprints.'}</p></details></>;
}
function BuildingBrowser({ map, choose, choice }: { map: LibreMap | null; choose: (value: FeatureChoice) => void; choice: FeatureChoice | null }) {
  const study = useStudy(), runId = study.selection.catalogue; const api = useMemo(() => createThermaClient(accessToken), []);
  const [search, setSearch] = useState(''), [cursor, setCursor] = useState(''), [error, setError] = useState('');
  const [page, setPage] = useState<import('openapi-typescript-helpers').Readable<components['schemas']['GisFeaturePage']> | null>(null);
  const key = JSON.stringify([study.projectId, study.aoiVersionId, runId, search, cursor]);const liveKey = useRef(key);liveKey.current = key;
  useEffect(() => { const c = new AbortController(); setPage(null); setError(''); if (runId) void api.GET('/gis/features', { signal: c.signal, params: { query: { projectId: study.projectId, aoiVersionId: study.aoiVersionId, runId, kind: 'building', search, cursor, withinStudy: true, limit: 25 } } }).then(r => { if (!r.data) throw new Error(r.error?.detail ?? 'Building inventory unavailable.'); if (!c.signal.aborted && liveKey.current === key) setPage(r.data); }).catch(e => { if (!c.signal.aborted) setError(e.message); }); return () => c.abort(); }, [api, key]);
  return <details className="gis-table"><summary>Browse building footprints · accessible map alternative</summary><label>Building name or source search<input type="search" maxLength={100} value={search} onChange={e => { setCursor(''); setSearch(e.target.value); }} /></label>
    {error && <p role="alert">{error}</p>}{!page && !error && <p role="status">Loading building page…</p>}{page?.items.length === 0 && <p>No mapped footprint matches; inventory completeness is unknown.</p>}
    <div className="study-feature-list">{page?.items.map(row => <div key={row.id}><button aria-pressed={choice?.id === row.id && choice.runId === runId} onClick={() => choose({ kind: 'urban', runId, id: row.id })}>{typeof row.tags === 'object' && row.tags && 'name' in row.tags ? String(row.tags.name) : String(row.source_id)}<small>{String(row.source_id)} · {row.height_m == null ? 'Unknown height' : `${format(row.height_m)}m · source-reported`}</small></button><button aria-label={`Zoom to building ${row.source_id}`} onClick={() => { choose({ kind: 'urban', runId, id: row.id }); zoomGeometry(map, row.geometry as MapGeometry); }}>Zoom</button></div>)}</div>
    <div className="gis-row"><button disabled={!cursor} onClick={() => setCursor('')}>First building page</button><button disabled={!page?.nextCursor} onClick={() => setCursor(page!.nextCursor!)}>Next building page</button></div></details>;
}
export function UrbanMorphologyPanel({ state, map, choice, choose, populationAvailable }: { state: ReturnType<typeof useMorphology>; map: LibreMap | null; choice: FeatureChoice | null; choose: (value: FeatureChoice) => void; populationAvailable: boolean }) {
  const study = useStudy(); const { data, busy, error } = state;const stats = data?.statistics;
  return <section className="gis-feature morphology-panel" aria-label="Urban morphology"><h3>Urban morphology</h3><p>Mapped footprints · local research · inventory completeness UNKNOWN.</p>
    <label>Morphology analysis area<select value={state.support} onChange={e => state.setSupport(e.target.value as MorphologySupport)}><option value="aoi">Existing study AOI</option><option value="polygon">Drawn analysis polygon</option><option value="object">Selected building / facility context</option><option value="context">Selected hotspot geographic context</option></select></label>
    {(state.support === 'object' || state.support === 'context') && <label>Morphology context buffer<select value={study.buffer} onChange={e => study.setBuffer(Number(e.target.value) as 0 | 100 | 300 | 500)}>{[0,100,300,500].map(n => <option key={n} value={n}>{n ? `${n} m` : 'Direct intersection'}</option>)}</select></label>}
    <label><input type="checkbox" disabled={!populationAvailable} checked={state.includePopulation} onChange={e => state.setIncludePopulation(e.target.checked)} />Include existing local population context</label>
    {busy && <StatusNotice kind="loading" title="Calculating geographic morphology">Intersecting retained footprints with authorized support.</StatusNotice>}{error && <StatusNotice kind="error" title="Morphology unavailable">{error}<button onClick={state.retry}>Retry morphology</button></StatusNotice>}{!study.selection.catalogue && <StatusNotice kind="empty" title="No building catalogue">Choose a retained urban catalogue in Layers.</StatusNotice>}
    {data && stats && <><section aria-label="Geographic morphology summary"><h4>Geographic morphology summary</h4><p>Inventory snapshot: {String((data.sources.buildings?.summary as Record<string,unknown> | undefined)?.snapshotAt ?? 'Unknown')}; reference date differs from observations.</p><dl>
      <dt>Mapped building footprints</dt><dd>{format(stats.mappedBuildingCount,0)} · total buildings unknown</dd><dt>Building density</dt><dd>{format(stats.buildingDensityPerKm2)} mapped records/km² of AOI support</dd>
      <dt>Unioned footprint area</dt><dd>{format(stats.footprintUnionAreaM2,0)} m²</dd><dt>Built-up area ratio</dt><dd>{percent(stats.builtUpRatio)} · mapped footprints only</dd><dt>Overlap removed from area sum</dt><dd>{format(stats.overlapRemovedAreaM2,0)} m²</dd><dt>Boundary-clipped records</dt><dd>{format(stats.boundaryClippedCount,0)}</dd>
      <dt>Height availability</dt><dd>{format(stats.knownHeightCount,0)} known / {format(stats.unknownHeightCount,0)} unknown · {percent(stats.heightCountCoverageFraction)} of records</dd><dt>Height footprint coverage</dt><dd>{percent(stats.heightFootprintCoverageFraction)} of unioned footprints</dd><dt>Supported extrusion</dt><dd>{format(stats.extrudableCount,0)} records · base and top supported</dd><dt>Height distribution · source-reported</dt><dd>Min {format(stats.heightMinimumM)} · median {format(stats.heightMedianM)} · mean {format(stats.heightMeanM)} · max {format(stats.heightMaximumM)} m</dd>
      <dt>Geographic support</dt><dd>{format(data.supportedAreaM2,0)} / {format(data.requestedAreaM2,0)} m² · {percent(data.aoiCoverageFraction)} of requested area</dd></dl><p>Dashed blue: requested analysis boundary · solid teal: AOI-supported boundary. Footprint geometry retains its source extent.</p>
      {data.status !== 'AVAILABLE' && <StatusNotice kind="partial" title="Partial geographic support">{data.nullReason ?? 'Requested region crosses the authorized AOI. Metrics use only its clipped support.'}</StatusNotice>}
      <button disabled={!data.supportedGeometry} onClick={() => zoomGeometry(map,data.supportedGeometry as MapGeometry)}>Fit morphology area</button>
    </section><details><summary>Height distribution & density definitions</summary>{data.heightDistribution.map(b => <p key={b.bin}>{b.bin}: {b.count} mapped records</p>)}<p>Density:250m equal-area display bins clipped to the analysis support; crossing footprints count in each intersected bin. Do not sum bin counts. Missing mapped objects never establish absence. Source heights are not independently measured or validated. No level-to-height conversion.</p></details>
      <section aria-label="Thermal morphology context"><h4>Thermal & vegetation context</h4><p>Descriptive spatial comparison; dates are independent. No causal heat or cooling inference.</p>
        {(['lst','ndvi'] as const).map(key => { const metric = data.descriptiveContext[key], source = data.sources[key]?.summary as Record<string,unknown> | undefined;return <div key={key}><strong>{key === 'lst' ? 'Observed LST · °C' : 'Observed NDVI · unitless'}</strong><p>Region mean {format(metric.region.mean,2)} · mapped-footprint mean {format(metric.mappedFootprints.mean,2)}</p><p>Valid region support {percent(metric.region.validCoverageFraction)} · valid footprint support {percent(metric.mappedFootprints.validCoverageFraction)}. {metric.region.nullReason}</p><p>Observation: {String(source?.sourceAcquiredAt ?? 'Unavailable · select a source in Layers')}. Native {String(key === 'lst' ? source?.nativeThermalSamplingMeters ?? 'Unknown' : source?.nativeOpticalMeters ?? 'Unknown')} m · analysis {String(source?.gridMeters ?? 'Unknown')} m; accepted-cell QA support.</p></div>; })}
        <p>LST is surface temperature, not air temperature or UTCI. NDVI is not measured canopy cover.2026 building inventory cannot establish2023 morphology.</p>
        {state.includePopulation && !data.populationContext && <p>Population context unavailable: {data.populationContextNullReason ?? 'UNSUPPORTED_GEOGRAPHIC_SUPPORT'}. Existing population view remains available.</p>}{data.populationContext && <p>WorldPop2020 modelled residential estimate on valid support: {format(data.populationContext.estimatedPopulationOnValidSupport)} · coverage {percent(data.populationContext.validCoverageFraction)}. Not occupancy or people present; existing population exports remain disabled.</p>}
      </section><details><summary>Morphology sources, resolution, QA & limitations</summary><ul>{data.limitations.map(l => <li key={l}>{l}</li>)}</ul><p>© OpenStreetMap contributors / ODbL · review PENDING · validation NOT_PERFORMED · comparability DRAFT.</p><pre tabIndex={0}>{JSON.stringify(data.sources,null,2)}</pre></details>
    </>}
    <BuildingBrowser map={map} choice={choice} choose={choose} />
  </section>;
}
