import { useEffect, useMemo, useRef, useState } from 'react';
import type { ExpressionSpecification, GeoJSONSource, Map as LibreMap } from 'maplibre-gl';
import type { Readable } from 'openapi-typescript-helpers';
import { createThermaClient } from './api/client';
import type { components } from './api/generated';
import { interventionLayerIds, type GisKind, type LayerSetting } from './gis';
import { accessToken } from './identity';
import { InterventionSimulationPanel, type SimulationOverlay } from './InterventionSimulation';
import { InterventionContext } from './InterventionContext';
import { interventionLabels, type InterventionOrigin, type InterventionType, type InterventionVersion } from './intervention';
import { ScenarioCanvas } from './ScenarioCanvas';
import { StatusNotice } from './StatusNotice';
import { proposalSelectionKey, useStudy } from './StudyContext';
import { zoomGeometry, type MapGeometry } from './useGisMap';

type Geometry = components['schemas']['Geometry'];
type Screening = Readable<components['schemas']['InterventionScreening']>;
type ScreeningInput = components['schemas']['InterventionScreeningRequest'];
type CandidateSelection = InterventionVersion['definition']['selection'];
type ChosenSegment = { kind: GisKind; runId: string; id: string };
export type ConstraintOverlay = { screening: Screening; selected: string | null };
const labels: Record<string,string> = {
  STUDY_BOUNDARY: 'Authorized study boundary', BUILDINGS: 'Mapped building footprints', WATER: 'Mapped water and wetlands',
  VEGETATION: 'Mapped vegetation', TRANSPORT: 'Mapped road infrastructure', INFRASTRUCTURE: 'Mapped rail and utility infrastructure',
  LAND_OWNERSHIP: 'Land ownership and rights of way', UNDERGROUND_UTILITIES: 'Underground utilities',
  REGULATORY_APPROVAL: 'Regulatory approval', ENGINEERING_FEASIBILITY: 'Engineering feasibility',
};
const outcomes: Record<components['schemas']['InterventionConstraint']['status'],string> = {
  CONFLICT_DETECTED: 'Conflict detected', NO_CONFLICT_DETECTED: 'No conflict detected',
  INSUFFICIENT_EVIDENCE: 'Insufficient evidence', NOT_EVALUATED: 'Not evaluated',
};
const reasons: Record<string,string> = {
  FOOTPRINT_WITHIN_AUTHORIZED_AOI: 'The footprint lies within the authorized study.',
  FOOTPRINT_EXTENDS_OUTSIDE_AUTHORIZED_AOI: 'Only the part inside the study was checked against inventory.',
  CONTEXT_ONLY_FOR_INTERVENTION: 'Mapped overlap is shown for site review. This check has no conflict rule for this intervention.',
  NO_RETAINED_CATALOGUE_SELECTED: 'Select a retained catalogue in Layers.',
  NO_AUTHORIZED_AOI_SUPPORT: 'The footprint has no area inside the authorized study.',
  NO_SUPPORTED_RECORDS_IN_RETAINED_INVENTORY: 'The retained inventory has no supporting records for this check.',
  MAPPED_GEOMETRY_OVERLAP: 'The footprint overlaps retained geometry.',
  NO_OVERLAP_IN_RETAINED_MAPPED_RECORDS: 'No overlap with retained mapped records. Unmapped conflicts remain unknown.',
  NO_SUPPORTED_SITE_EVIDENCE: 'No supported site evidence is available.',
};
const empty: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] };

export function useInterventionMap(map: LibreMap | null, overlay: ConstraintOverlay | null, setting?: LayerSetting) {
  useEffect(() => {
    if (!map || !overlay || !setting?.visible) return;
    const style = getComputedStyle(map.getContainer());
    const color = ['match', ['get', 'appearance'], 'conflict', style.getPropertyValue('--error').trim() || '#a3492e',
      'review', style.getPropertyValue('--warning-text').trim() || '#80502f', style.getPropertyValue('--secondary').trim() || '#396e78'] as ExpressionSpecification;
    const source = 'intervention-constraints';
    const features: GeoJSON.Feature[] = [];
    const chosen = overlay.selected;
    for (const constraint of overlay.screening.constraints) {
      if (chosen && chosen !== constraint.kind) continue;
      for (const feature of overlay.screening.overlays[constraint.kind] ?? []) {
        const appearance = feature.properties.intersection ? (constraint.status === 'CONFLICT_DETECTED' ? 'conflict' : 'review') : 'context';
        features.push({ ...feature, geometry: feature.geometry as unknown as GeoJSON.Geometry, properties: { ...feature.properties, appearance } });
      }
    }
    features.sort((a,b) => Number(a.properties?.intersection) - Number(b.properties?.intersection));
    const data: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features };
    if (!map.getSource(source)) {
      map.addSource(source, { type: 'geojson', data: empty });
      map.addLayer({ id: interventionLayerIds[0], type: 'fill', source, filter: ['==', '$type', 'Polygon'],
        paint: { 'fill-color': color, 'fill-opacity': ['case', ['get', 'intersection'], .72 * setting.opacity, .20 * setting.opacity] } });
      map.addLayer({ id: interventionLayerIds[1], type: 'line', source,
        paint: { 'line-color': color, 'line-width': ['case', ['get', 'intersection'], 4, 1.5], 'line-opacity': setting.opacity } });
      map.addLayer({ id: interventionLayerIds[2], type: 'circle', source, filter: ['==', '$type', 'Point'],
        paint: { 'circle-color': color, 'circle-radius': ['case', ['get', 'intersection'], 6, 3], 'circle-opacity': setting.opacity } });
    }
    (map.getSource(source) as GeoJSONSource).setData(data);
    for (const id of interventionLayerIds) map.moveLayer(id);
    return () => {
      for (const id of interventionLayerIds) if (map.getLayer(id)) map.removeLayer(id);
      if (map.getSource(source)) map.removeSource(source);
    };
  }, [map,overlay,setting?.visible,setting?.opacity]);
}

export function InterventionFeasibility({ map, initialVersion, canWrite, segment, browseSegments, populationRunId, setOverlay, temporary, facility, setSimulationOverlay }: {
  map: LibreMap | null; initialVersion?: InterventionVersion; canWrite: boolean; segment: ChosenSegment | null;
  browseSegments: () => void; populationRunId: string; setOverlay: (value: ConstraintOverlay | null) => void;
  temporary: MapGeometry; facility: ChosenSegment | null;
  setSimulationOverlay: (value: SimulationOverlay | null) => void;
}) {
  const study = useStudy();
  const { selection: s, projectId, aoiVersionId } = study;
  // Changing the displayed observation never rewrites the baseline of a saved version.
  const savedDefinition = initialVersion?.definition;
  const currentSelection: CandidateSelection = { projectId, aoiVersionId, catalogueRunId: s.catalogue || null,
    lstRunId: s.thermal || null, vegetationRunId: s.optical || null, bufferMeters: 0, hotspotRunId: null, componentId: null };
  const [openedVersion] = useState(initialVersion);
  const [pin, setPin] = useState(() => savedDefinition?.origin ? savedDefinition.selection.catalogueRunId : null);
  const selection = savedDefinition?.selection ?? { ...currentSelection, catalogueRunId: pin ?? currentSelection.catalogueRunId };
  const draft = study.interventionDraft?.selectionKey === proposalSelectionKey(selection) ? study.interventionDraft : null;
  const [type, setType] = useState<InterventionType>(draft?.type ?? savedDefinition?.interventionType ?? 'SHADE_STRUCTURE');
  const [origin, setOrigin] = useState<InterventionOrigin | null>(draft?.origin ?? savedDefinition?.origin ?? null);
  useEffect(() => {
    if (origin && !pin && draft) setPin(selection.catalogueRunId);
  }, [origin,pin,draft,selection.catalogueRunId]);

  return <section className="gis-feature intervention-feasibility" aria-label="Intervention feasibility">
    <h3>Intervention feasibility</h3>
    <p>Local research · user proposal · use mapped conflicts and context to plan site checks.</p>
    <label>Intervention type<select value={type} disabled={!!savedDefinition || !canWrite} onChange={e => setType(e.target.value as InterventionType)}>
      {Object.entries(interventionLabels).map(([value,label]) => <option key={value} value={value}>{label}</option>)}
    </select></label>
    <ScenarioCanvas selection={selection} initialVersion={openedVersion}
      canWrite={canWrite && (!openedVersion?.latestVersion || openedVersion.version === openedVersion.latestVersion)}
      intervention={{ type, origin, setOrigin: value => { setOrigin(value); setPin(s.catalogue); } }}
      tools={({ geometry,drawing,busy,dirty,setFootprint,simulation,setSimulation }) => <>
        <InterventionSimulationPanel key={type} type={type} geometry={geometry} simulation={simulation} setSimulation={setSimulation}
          catalogue={selection.catalogueRunId} disabled={drawing || busy} drawing={drawing} canWrite={canWrite}
          temporary={temporary} facility={facility} map={map} setOverlay={setSimulationOverlay} />
        <CandidateEvidence geometry={geometry} disabled={drawing || busy}
        canSeed={canWrite && !savedDefinition} dirty={dirty} type={type} origin={origin} setFootprint={setFootprint}
        selection={selection} map={map} segment={segment} browseSegments={browseSegments} setOverlay={setOverlay}
        populationRunId={populationRunId} />
      </>} />
  </section>;
}

function CandidateEvidence({ geometry, disabled, canSeed, dirty, type, origin, setFootprint, selection, map, segment, browseSegments, setOverlay, populationRunId }: {
  geometry: Geometry | null; disabled: boolean; canSeed: boolean; dirty: boolean; type: InterventionType; origin: InterventionOrigin | null;
  setFootprint: (geometry: Geometry, origin: InterventionOrigin) => void; selection: CandidateSelection; map: LibreMap | null;
  segment: ChosenSegment | null; browseSegments: () => void; setOverlay: (value: ConstraintOverlay | null) => void; populationRunId: string;
}) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [width, setWidth] = useState('');
  const [result, setResult] = useState<{ key: string; screening?: Screening; error?: string } | null>(null);
  const [running, setRunning] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [context, setContext] = useState(false);
  const request = useRef<AbortController | null>(null);
  const body: ScreeningInput = { projectId: selection.projectId, aoiVersionId: selection.aoiVersionId, catalogueRunId: selection.catalogueRunId,
    interventionType: type, proposalGeometry: geometry, origin, purpose: 'RESEARCH' };
  const key = JSON.stringify(body);
  const inputKey = JSON.stringify([key,segment?.id,width,disabled]);
  useEffect(() => {
    setRunning(false);
    return () => request.current?.abort();
  }, [inputKey]);
  const data = !disabled && result?.key === key ? result.screening : undefined;
  const overlay = useMemo(() => data ? { screening: data, selected } : null, [data,selected]);
  useEffect(() => { setOverlay(overlay); return () => setOverlay(null); }, [overlay,setOverlay]);

  async function screen(seed: InterventionOrigin | null = null) {
    request.current?.abort();
    const controller = new AbortController(); request.current = controller;
    setRunning(true); setResult(null); setSelected(null); setContext(false);
    try {
      const supplied = seed ? { ...body, proposalGeometry: null, origin: seed } : body;
      const response = await api.POST('/scenarios/screening', { signal: controller.signal, body: supplied });
      if (!response.data) {
        const problem = response.error as components['schemas']['Problem'] | undefined;
        throw new Error(problem?.detail ?? 'Candidate screening unavailable.');
      }
      if (controller.signal.aborted) return;
      const returned = response.data.proposalGeometry as Geometry;
      if (seed) {
        setFootprint(returned,seed);
        zoomGeometry(map,returned as MapGeometry);
      }
      setResult({ key: seed ? JSON.stringify({ ...body, proposalGeometry: returned, origin: seed }) : key, screening: response.data });
    } catch (error) {
      if (!controller.signal.aborted) setResult({ key, error: error instanceof Error ? error.message : 'Candidate screening unavailable.' });
    } finally {
      if (!controller.signal.aborted) setRunning(false);
    }
  }

  const matchingSegment = segment?.kind === 'urban' && segment.runId === selection.catalogueRunId ? segment : null;
  const enteredWidth = Number(width);
  return <>
    {canSeed && <details className="gis-table"><summary>Use a mapped pedestrian segment</summary>
      <p>Choose a retained pedestrian line on the map or in the feature table. Enter a full width to create an editable footprint.</p>
      <button disabled={!selection.catalogueRunId} onClick={browseSegments}>Browse mapped pedestrian segments</button>
      {matchingSegment && <p>Selected mapped line · {matchingSegment.id}</p>}
      <label>Assumed full width (m)<input type="number" step="any" min="1" max="30" value={width} onChange={e => setWidth(e.target.value)} /></label>
      <button disabled={!matchingSegment || enteredWidth<1 || enteredWidth>30 || disabled || running}
        onClick={() => matchingSegment && void screen({ segmentId: matchingSegment.id, widthMeters: enteredWidth })}>{geometry && dirty ? 'Replace footprint from selected segment' : 'Create footprint from selected segment'}</button>
    </details>}
    {origin && <p>Pedestrian origin · {data?.origin?.sourceId ?? origin.segmentId} · assumed {origin.widthMeters} m full width.</p>}
    <div className="gis-row"><button disabled={!geometry || disabled || running} onClick={() => void screen()}>Screen spatial constraints</button>
      <button disabled={!geometry} onClick={() => zoomGeometry(map,geometry as MapGeometry)}>Fit candidate footprint</button></div>
    {running && <StatusNotice kind="loading" title="Screening spatial constraints">Intersecting authorized study geometry and retained mapped records.</StatusNotice>}
    {result?.key === key && result.error && <StatusNotice kind="error" title="Screening unavailable">{result.error}</StatusNotice>}
    {data && <section aria-label="Constraint screening results">
      <h4>Constraint screening results</h4>
      <p>{data.requestedAreaM2.toFixed(1)} m² footprint · {data.supportedAreaM2.toFixed(1)} m² inside study · {(data.aoiCoverageFraction*100).toFixed(1)}% AOI support.</p>
      <p>{data.source ? `Retained OSM snapshot · ${String(data.source.summary.snapshotAt ?? 'date unavailable')} · © OpenStreetMap contributors / ODbL.` : 'No retained map inventory selected. Mapped constraints remain unknown.'}</p>
      {!data.coveredByStudy && <StatusNotice kind="partial" title="Footprint crosses the study boundary">Mapped checks use the authorized portion. Edit the footprint to lie within the study before saving.</StatusNotice>}
      <div className="study-feature-list" aria-label="Spatial constraint checks">
        {data.constraints.map(check => <div className="constraint-check" key={check.kind}>
          <button aria-pressed={selected === check.kind} disabled={!data.overlays[check.kind]?.length}
            aria-label={`Highlight ${labels[check.kind]}`} onClick={() => setSelected(value => value === check.kind ? null : check.kind)}>
            <span>{labels[check.kind]}</span><strong data-outcome={check.status}>{outcomes[check.status]}</strong>
          </button>
          <small>{reasons[check.reason] ?? check.reason}{check.hitCount != null ? ` · ${check.hitCount} mapped intersections` : ''}
            {check.overlapAreaM2 ? ` · ${check.overlapAreaM2.toFixed(1)} m²` : ''}{check.overlapLengthM ? ` · ${check.overlapLengthM.toFixed(1)} m` : ''}</small>
          {selected === check.kind && check.displayedIntersectionSourceIds?.length ? <small>{check.displayedIntersectionSourceIds.join(', ')}</small> : null}
          {check.intersectionDisplayPartial && <small>Map preview bounded. Totals include all evaluated intersections.</small>}
        </div>)}
      </div>
      <details><summary>Screening evidence and limitations</summary>
        <ul>{data.limitations.map(item => <li key={item}>{item}</li>)}</ul>
        <p>Algorithm {data.algorithmVersion} · {data.metricCrs} · Review PENDING · independent validation NOT_PERFORMED · local research only.</p>
        <pre tabIndex={0}>{JSON.stringify({ source: data.source, origin: data.origin, checks: data.constraints },null,2)}</pre>
      </details>
      <details onToggle={e => setContext(e.currentTarget.open)}><summary>Candidate planning context</summary>
        {context && data.supportedAreaM2 > 0 && <InterventionContext key={key} screening={data}
          scope={{ projectId: selection.projectId, aoiVersionId: selection.aoiVersionId, catalogueRunId: selection.catalogueRunId,
            thermalRunId: selection.lstRunId, opticalRunId: selection.vegetationRunId }} populationRunId={populationRunId} />}
        {context && data.supportedAreaM2 <= 0 && <p>Planning context unavailable · footprint outside the authorized study.</p>}
      </details>
    </section>}
  </>;
}
