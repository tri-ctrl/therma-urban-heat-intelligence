import { useEffect, useMemo, useState } from 'react';
import type { GeoJSONSource, Map as LibreMap } from 'maplibre-gl';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { useStudy } from './StudyContext';
import { StatusNotice } from './StatusNotice';
import { zoomGeometry, type MapGeometry } from './useGisMap';
import type { FeatureChoice, LayerSetting } from './gis';
import type { components } from './api/generated';
export type ShadowResult = import('openapi-typescript-helpers').Readable<components['schemas']['ShadowResult']>;
const empty: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] };
export const shadowNumber = (v: number | null | undefined, digits = 1) => v == null ? 'Unavailable' : v.toLocaleString('en', { maximumFractionDigits: digits });
export const shadowTime = (minutes: number) => `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`;
export function useShadowSimulation(enabled: boolean, choice: FeatureChoice | null, temporary: MapGeometry, pedestrian = false) {
  const study = useStudy(), s = study.selection;
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [date, setDate] = useState(() => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Dubai', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()));
  const [minutes, setMinutes] = useState(720), [zone, setZone] = useState('Asia/Dubai');
  const [support, setSupport] = useState<'aoi' | 'polygon' | 'object'>('aoi');
  const [playing, setPlaying] = useState(false), [revision, setRevision] = useState(0);
  const [facility, setFacility] = useState<{ project: string; aoi: string; choice: FeatureChoice } | null>(null);
  const facilityChoice = facility?.project === study.projectId && facility.aoi === study.aoiVersionId && facility.choice.runId === s.catalogue ? facility.choice : null;
  const receiverChoice = pedestrian ? facilityChoice : choice;
  const body: components['schemas']['ShadowQuery'] = { projectId: study.projectId, aoiVersionId: study.aoiVersionId, catalogueRunId: s.catalogue, bufferMeters: support === 'object' ? study.buffer : 0, date, localTime: shadowTime(minutes), timezone: zone, purpose: 'RESEARCH' };
  let invalid = !date || !zone.trim() ? 'Simulation date and explicit IANA timezone are required.' : '';
  if (support === 'polygon') { if (temporary?.type === 'Polygon') body.geometry = temporary as components['schemas']['Geometry']; else invalid = 'Draw or enter an analysis polygon using Spatial query & metric measurement in Layers.'; }
  if (pedestrian) body.pedestrianMode = true;
  if (support === 'object') {
    if (receiverChoice?.kind === 'urban' && receiverChoice.runId === s.catalogue) body.objectId = receiverChoice.id;
    else invalid = pedestrian ? 'Choose a retained facility for pedestrian buffer context.' : 'Select a mapped building or facility in the current catalogue; point/line facilities require a100/300/500m buffer.';
    if (pedestrian && !study.buffer) body.bufferMeters = 100;
  }
  const baseKey = JSON.stringify([enabled, body, revision, invalid]);
  const [comparisonKey, setComparisonKey] = useState('');
  useEffect(() => { setComparisonKey(''); }, [baseKey]);
  if (pedestrian && comparisonKey === baseKey) body.comparePedestrian = true;
  const key = JSON.stringify([baseKey, body.comparePedestrian]);
  const [state, setState] = useState<{ key: string; data: ShadowResult | null; busy: boolean; error: string }>({ key: '', data: null, busy: false, error: '' });
  useEffect(() => {
    const c = new AbortController();setState({ key, data: null, busy: false, error: invalid });
    if (!enabled || !s.catalogue || invalid) return () => c.abort();
    setState({ key, data: null, busy: true, error: '' });
    const timer = setTimeout(() => {
      void api.POST('/gis/shadows', { signal: c.signal, body }).then(r => {
        if (!r.data) throw new Error((r.error as { detail?: string } | undefined)?.detail ?? 'Shadow simulation unavailable. Retry.');
        if (!c.signal.aborted) setState({ key, data: r.data, busy: false, error: '' });
      }).catch(e => { if (!c.signal.aborted) { setPlaying(false);setState({ key, data: null, busy: false, error: e.message }); } });
    }, 300);
    return () => { clearTimeout(timer);c.abort(); };
  }, [api, key]);
  // A current result is required before each next step; no request queue or year precompute.
  useEffect(() => { setPlaying(false); }, [enabled, study.projectId, study.aoiVersionId, s.catalogue, support, receiverChoice?.id, date, zone, pedestrian]);
  const current = state.key === key ? state : { data: null, busy: enabled && !!s.catalogue && !invalid, error: invalid };
  useEffect(() => {
    if (!playing || !enabled || current.busy || !current.data || current.error) return;
    if (minutes >= 1425) { setPlaying(false);return; }
    const t = setTimeout(() => setMinutes(m => m + 15), 1500);return () => clearTimeout(t);
  }, [playing, enabled, current.busy, current.data, current.error, minutes]);
  return {
    ...current, date, setDate, minutes, setMinutes, zone, setZone, support, setSupport, playing, setPlaying,
    retry: () => setRevision(n => n + 1),
    compare: () => { setPlaying(false); setComparisonKey(baseKey); },
    facilityChoice,
    selectFacility: (value: FeatureChoice) => {
      setFacility({ project: study.projectId, aoi: study.aoiVersionId, choice: value });
      setSupport('object');
      if (!study.buffer) study.setBuffer(100);
    },
  };
}
export function useShadowMap(map: LibreMap | null, data: ShadowResult | null, layers: LayerSetting[], threeD: boolean) {
  useEffect(() => {
    if (!map) return;
    for (const id of ['shadow-projected', 'shadow-eligible', 'shadow-unknown', 'shadow-excluded']) {
      if (!map.getSource(id)) map.addSource(id, { type: 'geojson', data: empty });
      if (!map.getLayer(id)) map.addLayer({ id, type: 'fill', source: id, paint: { 'fill-color': id === 'shadow-projected' ? '#43465e' : id === 'shadow-eligible' ? '#32877a' : id === 'shadow-unknown' ? '#b8b2a6' : '#cf9357', 'fill-opacity': .65, 'fill-outline-color': id === 'shadow-projected' ? '#393d56' : '#78796e' } });
      const buildings = (data?.buildingLayer as unknown as GeoJSON.FeatureCollection | undefined)?.features ?? [];
      const selected = buildings.filter(f => id === 'shadow-eligible' ? f.properties?.eligible : id === 'shadow-unknown' ? f.properties?.heightM == null : !f.properties?.eligible && f.properties?.heightM != null);
      (map.getSource(id) as GeoJSONSource).setData(id === 'shadow-projected' ? data?.shadowLayer as unknown as GeoJSON.FeatureCollection ?? empty : { type: 'FeatureCollection', features: selected });
      const setting = layers.find(l => l.id === id);map.setLayoutProperty(id, 'visibility', data && setting?.visible ? 'visible' : 'none');map.setPaintProperty(id, 'fill-opacity', setting?.opacity ?? .65);
    }
    // Ground projection remains beneath the existing footprint and extrusion context.
    if (map.getLayer('building-footprints')) map.moveLayer('shadow-projected', 'building-footprints');
    for (const id of ['shadow-requested', 'shadow-supported']) {
      if (!map.getSource(id)) { map.addSource(id, { type: 'geojson', data: empty });map.addLayer({ id, type: 'line', source: id, paint: { 'line-color': '#297b81', 'line-width': 2, ...(id === 'shadow-requested' ? { 'line-dasharray': [3, 2] } : {}) } }); }
      const geometry = id === 'shadow-requested' ? data?.requestedGeometry : data?.supportedGeometry;
      (map.getSource(id) as GeoJSONSource).setData(geometry ? { type: 'Feature', geometry: geometry as unknown as GeoJSON.Geometry, properties: {} } : empty);
      map.setLayoutProperty(id, 'visibility', data ? 'visible' : 'none');
    }
    for (const id of ['gis-selected', 'gis-selected-point', 'gis-hover', 'gis-hover-point']) if (map.getLayer(id)) map.moveLayer(id);
  }, [map, data, layers, threeD]);
}
export function ShadowTimeFields({ state }: { state: { date: string; setDate: (value: string) => void; zone: string; setZone: (value: string) => void;
    minutes: number; setMinutes: (value: number) => void } }) {
  return <>
    <label>Simulation date<input type="date" min="1900-01-01" max="2100-12-31" value={state.date} onChange={e => state.setDate(e.target.value)} /></label>
    <label>Simulation timezone<input value={state.zone} onChange={e => state.setZone(e.target.value)} /></label>
    <label>Simulation local time · {shadowTime(state.minutes)}<input aria-label="Simulation local time" type="range" min="0" max="1425" step="15" value={state.minutes} onChange={e => state.setMinutes(Number(e.target.value))} /></label>
  </>;
}

export function ShadowTimeControls({ state }: { state: ReturnType<typeof useShadowSimulation> }) {
  const { busy, data, error } = state;
  return <>
    <ShadowTimeFields state={{ ...state, setDate: value => { state.setPlaying(false); state.setDate(value); },
      setMinutes: value => { state.setPlaying(false); state.setMinutes(value); } }} />
    <div className="gis-row"><output aria-label="Selected simulation time">{state.date} · {shadowTime(state.minutes)} · {state.zone}</output><button disabled={busy || !data || !!error} aria-pressed={state.playing} onClick={() => state.setPlaying(p => !p)}>{state.playing ? 'Pause shadow playback' : 'Play shadow time'}</button></div>
    <p>15-minute steps; playback waits for each result and stops at23:45. No shade duration or solar-access classification.</p>
  </>;
}

export function ShadowSimulationPanel({ state, map, choose }: { state: ReturnType<typeof useShadowSimulation>; map: LibreMap | null; choose: (value: FeatureChoice) => void }) {
  const study = useStudy(), { data, busy, error } = state;
  const buildings = data?.buildingLayer?.features ?? [];
  return <section className="gis-feature shadow-panel" aria-label="Shadow simulation"><h3>Shadow simulation</h3>
    <p><strong>MODELLED · PARTIAL · LOCAL RESEARCH</strong></p><p>Modelled shadow from supported buildings. Simulation time is independent of the LST observation timeline.</p>
    <ShadowTimeControls state={state} />
    <label>Shadow analysis area<select value={state.support} onChange={e => state.setSupport(e.target.value as typeof state.support)}><option value="aoi">Existing study AOI</option><option value="polygon">Drawn analysis polygon</option><option value="object">Selected building / facility buffer</option></select></label>
    {state.support === 'object' && <section aria-label="Facility buffer shadow context"><h4>Building / facility buffer shadow context</h4><label>Shadow context buffer<select value={study.buffer} onChange={e => study.setBuffer(Number(e.target.value) as 0 | 100 | 300 | 500)}>{[0,100,300,500].map(n => <option key={n} value={n}>{n ? `${n} m` : 'Building footprint intersection'}</option>)}</select></label><p>Selected object {study.selection.object || 'None'}. Buffer point or line facilities. Supported shadows can originate beyond this receiver boundary.</p></section>}
    {study.facilities.length > 0 && <details><summary>Existing selected facilities</summary>{study.facilities.map(f => <button key={f.id} onClick={() => { choose({kind:'urban',runId:f.runId,id:f.id});state.setSupport('object');if (!study.buffer) study.setBuffer(100); }}>Inspect shadow context · {f.id}</button>)}</details>}
    {busy && <StatusNotice kind="loading" title="Calculating modelled building shadows">Obsolete geometry is cleared. Using retained footprints and source heights.</StatusNotice>}
    {error && <StatusNotice kind="error" title="Shadow simulation unavailable">{error}<button onClick={state.retry}>Retry shadow simulation</button></StatusNotice>}
    {!study.selection.catalogue && <StatusNotice kind="empty" title="No retained building catalogue">Choose an authorized catalogue in Layers.</StatusNotice>}
    {data && <><section aria-label="Solar position"><h4>Solar position</h4><p>Azimuth {shadowNumber(data.solar?.azimuthDegrees,2)}° clockwise from true north · elevation {shadowNumber(data.solar?.elevationDegrees,2)}° unrefracted.</p><p>Daylight {data.solar ? data.solar.daylightAvailable ? 'available geometrically' : 'unavailable' : 'unknown'} · {data.solar?.status} · {data.simulation?.timeUtc}</p><p>NREL SPA · {data.solar?.library} · no atmospheric refraction; reference altitude0m is assumed.</p></section>
    {data.status === 'UNSUPPORTED' && <StatusNotice kind="partial" title="Projection unsupported">{data.nullReason} · No current shadow geometry. Missing results remain unavailable.</StatusNotice>}
    <section aria-label="Geographic shadow summary"><h4>Geographic shadow summary</h4><dl><dt>Modelled ground shadow intersection</dt><dd>{shadowNumber(data.modelledShadowIntersectionAreaM2)} m²</dd><dt>Modelled shadow area fraction</dt><dd>{shadowNumber(data.modelledShadowAreaFraction == null ? null : data.modelledShadowAreaFraction * 100,2)}% of AOI-supported requested area</dd><dt>Modelled unioned ground shadow · study AOI</dt><dd>{shadowNumber(data.modelledUnionedShadowAreaM2)} m²</dd><dt>Requested / AOI-supported area</dt><dd>{shadowNumber(data.requestedAreaM2,0)} / {shadowNumber(data.supportedAreaM2,0)} m²</dd><dt>Mapped building footprint area · analysis region</dt><dd>{shadowNumber(data.buildingFootprintAreaM2)} m² · excluded from ground shadows</dd><dt>Maximum modelled projection / required caster search distance</dt><dd>{shadowNumber(data.maximumShadowLengthM)} m · surrounding inventory incomplete</dd></dl><button disabled={!data.supportedGeometry} onClick={() => zoomGeometry(map,data.supportedGeometry as MapGeometry)}>Fit shadow analysis area</button><p>Union removes overlaps. The fraction describes this partial model; areas outside it are UNKNOWN, never confirmed sunlit.</p></section>
    <section aria-label="Shadow support and limitations"><h4>Missing heights & partial support</h4><p>{data.eligibleObjectCount ?? 'Unknown'} eligible shadow-casting objects · {data.excludedObjectCount ?? 'Unknown'} excluded records · {data.unknownHeightCount ?? 'Unknown'} polygon heights unknown.</p><p>Inventory completeness UNKNOWN. Missing heights are not zero. Flat horizontal reference surface assumed. Terrain effects and tree shadows unsupported. External AOI occluders may cast into the study and are not completely inventoried.</p><p>Height sources and classes are retained per object; source-reported height measurement method and accuracy UNKNOWN. No independently validated real-world shadow accuracy.</p>{data.limitations.map((text,i) => <p key={i}>{text}</p>)}<details><summary>Source & calculation evidence</summary><pre>{JSON.stringify({source:data.source,algorithm:data.algorithm,solar:data.solar,simulation:data.simulation,projection:data.projectionCrs,area:data.areaCrs},null,2)}</pre></details></section>
    <details className="gis-table"><summary>Shadow building inventory · {buildings.length} footprints</summary><table><caption>Retained heights and independent shadow eligibility · OSM / ODbL</caption><thead><tr><th>Source</th><th>Height</th><th>Casting support</th><th>Inspect</th></tr></thead><tbody>{buildings.map((item,i) => { const f = item as unknown as GeoJSON.Feature;const p = f.properties!;return <tr key={String(p.id ?? i)}><td>{p.sourceId}<br />{p.heightClass}<br />{p.heightSource}</td><td>{shadowNumber(p.heightM)} m<br />Base {shadowNumber(p.baseM)} m</td><td>{p.eligible ? 'Eligible opaque prism' : p.exclusionReason}</td><td><button onClick={() => { choose({kind:'urban',runId:study.selection.catalogue,id:String(p.id)});zoomGeometry(map,f.geometry); }}>Inspect shadow building {p.sourceId}</button></td></tr>; })}</tbody></table></details></>}
  </section>;
}
