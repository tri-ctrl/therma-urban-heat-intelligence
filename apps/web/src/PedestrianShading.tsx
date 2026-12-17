import { useEffect, useState } from 'react';
import type { GeoJSONSource, Map as LibreMap } from 'maplibre-gl';
import type { Readable } from 'openapi-typescript-helpers';
import type { components } from './api/generated';
import type { FeatureChoice, LayerSetting } from './gis';
import { ShadowTimeControls, shadowNumber, type useShadowSimulation } from './ShadowSimulation';
import { StatusNotice } from './StatusNotice';
import { useStudy } from './StudyContext';
import { zoomGeometry, type MapGeometry } from './useGisMap';

type Data = Readable<components['schemas']['PedestrianShading']>;
type Segment = Data['infrastructureLayer']['features'][number];
const empty: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] };
const metres = (value?: number | null) => value == null ? 'Unavailable' : `${shadowNumber(value, 2)} m`;
const percentage = (value?: number | null) => value == null ? 'Unavailable' : `${shadowNumber(value * 100, 2)}%`;
const caption = (value?: string | null) => value ? value.toLowerCase().replaceAll('_', ' ') : '';

export const pedestrianLineLayers = [
  { id: 'pedestrian-infrastructure', key: 'infrastructureLayer', token: '--secondary', width: 5 },
  { id: 'pedestrian-unresolved', key: 'unresolvedLayer', token: '--warning-text', width: 3 },
  { id: 'pedestrian-shaded', key: 'shadedLayer', token: '--selection', width: 4 },
] as const;

export function usePedestrianMap(map: LibreMap | null, data: Data | undefined, layers: LayerSetting[]) {
  useEffect(() => {
    if (!map) return;
    const tokens = getComputedStyle(document.documentElement);
    for (const { id, key, token, width } of pedestrianLineLayers) {
      if (!map.getSource(id)) map.addSource(id, { type: 'geojson', data: empty });
      if (!map.getLayer(id)) {
        map.addLayer({ id, type: 'line', source: id, layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: {
          'line-color': tokens.getPropertyValue(token).trim(), 'line-width': width,
          ...(id === 'pedestrian-unresolved' ? { 'line-dasharray': [2, 2] } : {}),
        } });
      }
      (map.getSource(id) as GeoJSONSource).setData(data ? data[key] as unknown as GeoJSON.FeatureCollection : empty);
      const setting = layers.find(l => l.id === id);
      map.setLayoutProperty(id, 'visibility', data && setting?.visible ? 'visible' : 'none');
      map.setPaintProperty(id, 'line-opacity', setting?.opacity ?? 1);
    }
    for (const id of ['gis-selected', 'gis-selected-point', 'gis-hover', 'gis-hover-point']) if (map.getLayer(id)) map.moveLayer(id);
  }, [map, data, layers]);
}

function SegmentTable({ features, selected, onSelect }: {
  features: Segment[]; selected: string; onSelect: (feature: Segment) => void;
}) {
  const [page, setPage] = useState(0);
  const pageSize = 12;
  const index = features.findIndex(feature => feature.properties.id === selected);
  useEffect(() => { if (index >= 0) setPage(Math.floor(index / pageSize)); }, [index]);
  const currentPage = Math.min(page, Math.max(0, Math.ceil(features.length / pageSize) - 1));
  const start = currentPage * pageSize;
  if (!features.length) return null;
  return <details className="gis-table"><summary>Mapped pedestrian segments · {features.length}</summary>
    <table><caption>Stable source segments · per-segment lengths can overlap</caption><thead><tr><th scope="col">Source</th><th scope="col">Mapped</th><th scope="col">Modelled shaded</th></tr></thead>
      <tbody>{features.slice(start, start + pageSize).map(feature => {
        const p = feature.properties;
        return <tr key={p.id}><td><button aria-pressed={selected === p.id} onClick={() => onSelect(feature)}>{p.sourceId}</button><br />{caption(p.classification)}</td>
          <td>{metres(p.mappedLengthM)}</td><td>{metres(p.modelledShadedLengthM)}</td></tr>;
      })}</tbody>
    </table>
    <div className="gis-row"><button disabled={!currentPage} onClick={() => setPage(currentPage - 1)}>Previous segments</button>
      <span>{start + 1}–{Math.min(start + pageSize, features.length)} of {features.length}</span>
      <button disabled={start + pageSize >= features.length} onClick={() => setPage(currentPage + 1)}>Next segments</button></div>
  </details>;
}

function LengthSummary({ data }: { data: Pick<Data, 'mappedLengthM' | 'aoiMappedLengthM' | 'supportedLengthM' | 'modelledShadedLengthM' | 'modelledShadedFraction' | 'unresolvedLengthM'> }) {
  return <dl>
    <dt>Mapped pedestrian length</dt><dd>{metres(data.mappedLengthM)}</dd>
    <dt>Mapped within the AOI</dt><dd>{metres(data.aoiMappedLengthM)}</dd>
    <dt>Supported analysis length</dt><dd>{metres(data.supportedLengthM)}</dd>
    <dt>Modelled shaded length</dt><dd>{metres(data.modelledShadedLengthM)}</dd>
    <dt>Modelled shaded fraction of supported length</dt><dd>{percentage(data.modelledShadedFraction)}</dd>
    <dt>Remaining unresolved length</dt><dd>{metres(data.unresolvedLengthM)}</dd>
  </dl>;
}

export function PedestrianShadingPanel({ state, map, choice, choose }: {
  state: ReturnType<typeof useShadowSimulation>; map: LibreMap | null; choice: FeatureChoice | null; choose: (choice: FeatureChoice) => void;
}) {
  const study = useStudy();
  const response = state.data;
  const data = response?.pedestrian;
  const facility = response?.pedestrianFacility;
  const segments = data?.infrastructureLayer.features ?? [];
  const selectedId = choice?.kind === 'urban' ? choice.id : '';
  const selected = segments.find(feature => feature.properties.id === selectedId)?.properties;
  const areaCoverage = response?.supportedAreaM2 != null && response.requestedAreaM2 ? response.supportedAreaM2 / response.requestedAreaM2 : null;
  return <section className="gis-feature pedestrian-panel" aria-label="Pedestrian shading">
    <h3>Pedestrian shading</h3>
    <p><strong>MODELLED · PARTIAL · LOCAL RESEARCH</strong></p>
    <p>Mapped pedestrian lines intersected by supported building shadows at the selected simulation time.</p>
    <ShadowTimeControls state={state} />
    <label>Pedestrian analysis area<select value={state.support} onChange={e => state.setSupport(e.target.value as typeof state.support)}>
      <option value="aoi">Existing study AOI</option><option value="polygon">Drawn analysis polygon</option><option value="object">Selected facility buffer</option>
    </select></label>
    {state.support === 'object' && <section aria-label="Facility pedestrian context">
      <h4>Facility pedestrian context</h4>
      <p>Choose a school, hospital, park or transport stop using the map or mapped feature table. The buffer stays selected while you inspect segments.</p>
      <button disabled={choice?.kind !== 'urban' || !!selected} onClick={() => { if (choice) state.selectFacility(choice); }}>Use selected facility</button>
      {study.facilities.filter(f => f.runId === study.selection.catalogue).map(f => <button key={f.id} onClick={() => state.selectFacility({ kind: 'urban', ...f })}>Use compared facility {f.id.slice(0, 8)}</button>)}
      <label>Pedestrian facility buffer<select value={study.buffer || 100} onChange={e => study.setBuffer(Number(e.target.value) as 100 | 300 | 500)}>
        {[100, 300, 500].map(n => <option key={n} value={n}>{n} m</option>)}
      </select></label>
      {facility && <><p><strong>{facility.name || facility.sourceId}</strong> · {facility.categories.map(caption).join(', ')} · {facility.bufferMeters} m</p>
        <p>{percentage(areaCoverage)} of the requested buffer area lies within the authorized AOI. Nearby mapped lines have unverified access and connectivity.</p>
        {data && <p>{metres(data.modelledShadedLengthM)} modelled shaded · {metres(data.supportedLengthM)} supported · {metres(data.unresolvedLengthM)} unresolved</p>}
        <button disabled={!response?.supportedGeometry} onClick={() => zoomGeometry(map, response?.supportedGeometry as MapGeometry)}>Fit facility buffer support</button>
      </>}
    </section>}
    {state.busy && <StatusNotice kind="loading" title="Calculating pedestrian shading">Using the selected time and retained catalogue.</StatusNotice>}
    {state.error && <StatusNotice kind="error" title="Pedestrian shading unavailable">{state.error} <button onClick={state.retry}>Retry pedestrian shading</button></StatusNotice>}
    {!study.selection.catalogue && <StatusNotice kind="empty" title="No retained pedestrian catalogue">Choose an authorized catalogue in Layers.</StatusNotice>}
    {selected && <section aria-label="Pedestrian segment inspection"><h4>Pedestrian segment inspection</h4>
      <p><strong>{selected.sourceId}</strong> · {caption(selected.classification)} · OSM version {selected.sourceVersion}</p>
      <LengthSummary data={selected} />
      {selected.nullReason && <p>Segment support unavailable · {caption(selected.nullReason)}</p>}
      <p>Access {selected.attributes.foot || selected.attributes.access || 'unknown'} · surface {selected.attributes.surface || 'unknown'} · wheelchair access {selected.attributes.wheelchair || 'unknown'}</p>
      <p>OSM feature update {selected.sourceUpdatedAt ?? caption(selected.timestampNullReason)}. The shared feature inspector retains the source geometry.</p>
    </section>}
    {data && <section aria-label="Geographic pedestrian summary"><h4>Geographic pedestrian summary</h4>
      <p>{data.mappedSegmentCount} retained segments in the request · {data.gradeExcludedSegmentCount} grade-separated or covered · {percentage(areaCoverage)} geographic AOI support by area</p>
      <LengthSummary data={data} />
      <p>Lengths use metres in {data.lengthCrs}. Geographic totals count coincident lines once. Unresolved includes every mapped metre outside the modelled shaded result.</p>
      <button disabled={!response?.supportedGeometry} onClick={() => zoomGeometry(map, response?.supportedGeometry as MapGeometry)}>Fit pedestrian analysis area</button>
    </section>}
    {response && (response.status === 'UNSUPPORTED' || data?.status === 'UNSUPPORTED') && <StatusNotice kind="partial" title="Pedestrian model support unavailable">
      {caption(data?.nullReason ?? response.nullReason)}. Shaded length and fraction remain unavailable.
    </StatusNotice>}
    {response && data && <section aria-label="Pedestrian time comparison"><h4>Pedestrian time comparison</h4>
      <p>Three snapshots on {state.date} · {state.zone}. Each uses the same geographic support and source inventory.</p>
      {!data.comparison && <button onClick={state.compare}>Compare morning, midday and afternoon</button>}
      {data.comparison && <div className="gis-table pedestrian-comparison"><table><caption>Modelled building-shadow intersection</caption>
        <thead><tr><th scope="col">Local time</th><th scope="col">Shaded length</th><th scope="col">Fraction of support</th></tr></thead>
        <tbody>{data.comparison.map(sample => <tr key={sample.localTime}>
          <th scope="row">{sample.label} · {sample.localTime}</th><td>{metres(sample.modelledShadedLengthM)}{sample.nullReason && <><br />{caption(sample.nullReason)}</>}</td>
          <td>{sample.modelledShadedFraction != null && <meter min={0} max={1} value={sample.modelledShadedFraction} aria-label={`${sample.label} modelled shaded fraction`} />}{percentage(sample.modelledShadedFraction)}</td>
        </tr>)}</tbody>
      </table></div>}
    </section>}
    {response && <section aria-label="Pedestrian shade coverage and methodology"><h4>Coverage and methodology</h4>
      <p><strong>Partial support.</strong> {response.eligibleObjectCount ?? 'Unknown'} eligible building casters · {response.unknownHeightCount ?? 'Unknown'} unknown-height footprints. Terrain, tree shadows and unrecorded external occluders remain unresolved. Grade-separated and covered paths and mapped building footprints are excluded from the flat-ground support.</p>
      <p>Unresolved segments have unknown shade conditions. Inventory completeness and source accuracy are unknown. Lengths describe flat, horizontal geometry, and access and route continuity remain unverified.</p>
      <p>© OpenStreetMap contributors / ODbL · independent validation not performed.</p>
      <details><summary>Source and calculation evidence</summary>
        {response.limitations.map(text => <p key={text}>{text}</p>)}
        <pre>{JSON.stringify({ source: response.source, shadowAlgorithm: response.algorithm, pedestrianAlgorithm: data?.algorithm, simulation: response.simulation }, null, 2)}</pre>
      </details>
    </section>}
    {data && <SegmentTable features={segments} selected={selectedId} onSelect={feature => {
      choose({ kind: 'urban', runId: study.selection.catalogue, id: feature.properties.id });
      zoomGeometry(map, feature.geometry as MapGeometry);
    }} />}
  </section>;
}
