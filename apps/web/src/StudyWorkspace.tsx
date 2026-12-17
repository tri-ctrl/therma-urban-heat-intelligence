import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import type { Map as LibreMap } from 'maplibre-gl';
import { initialLayers, categories, type Basemap, type FeatureChoice, type GisKind, type LayerSetting } from './gis';
import { useGisMap, zoomGeometry, type MapGeometry } from './useGisMap';
import { GisLayers, BasemapAdmin, FeatureInspector, FeatureTable } from './GisPanels';
import { PopulationPanel, usePopulationInventory, usePopulationMap } from './PopulationContext';
import { FacilityComparisonPanel, useFacilityComparison, useFacilityComparisonMap } from './FacilityComparison';
import { UrbanMorphologyPanel, MorphologyCamera, useMorphology, useMorphologyMap } from './UrbanMorphology';
import { ShadowSimulationPanel, useShadowSimulation, useShadowMap } from './ShadowSimulation';
import { PedestrianShadingPanel, usePedestrianMap } from './PedestrianShading';
import { VegetationPanel, useVegetation, useVegetationMap } from './VegetationIntelligence';
import { GisQueryTools } from './GisQueryTools';
import { GisTimeline } from './GisTimeline';
import { GisComparison } from './GisComparison';
import { GisDashboard } from './GisDashboard';
import { ProposalCatalogue } from './ProposalCatalogue';
import { StudyProvider, useStudy } from './StudyContext';
import { WorkspaceMap } from './WorkspaceMap';
import { InterventionFeasibility, useInterventionMap, type ConstraintOverlay } from './InterventionFeasibility';
import { useInterventionSimulationMap, type SimulationOverlay } from './InterventionSimulation';
import { isInterventionVersion } from './intervention';
import { StudyAnalysis } from './StudyAnalysis';
import { WorkspaceLayout, MapToolbar, useWorkspacePanels } from './WorkspaceLayout';
import { StatusNotice } from './StatusNotice';
import { createThermaClient } from './api/client';
import { accessToken, identity } from './identity';
import { preferenceKey, readPreferences, writePreferences } from './mapPreferences';
import { ResearchExports } from './ResearchExports';
import { approvedStudyWindow } from './studyMetadata';
import type { components } from './api/generated';
const DataStudio = lazy(() => import('./DataStudio').then(m => ({ default: m.DataStudio })));
type Aoi = components['schemas']['AoiVersion'];
export function StudyWorkspace({ projectId, aoi, dataMode, canWrite }: { projectId: string; aoi: Aoi; dataMode: 'REAL' | 'SYNTHETIC'; canWrite: boolean }) {
  return <StudyProvider key={`${projectId}:${aoi.id}`} projectId={projectId} aoiVersionId={aoi.id}><ConnectedStudy aoi={aoi} dataMode={dataMode} canWrite={canWrite} /></StudyProvider>;
}
function ConnectedStudy({ aoi, dataMode, canWrite }: { aoi: Aoi; dataMode: 'REAL' | 'SYNTHETIC'; canWrite: boolean }) {
  const study = useStudy(); const { snapshot, selection: s, select, mode, setMode } = study;
  const api = useMemo(() => createThermaClient(accessToken), []);
  const population = usePopulationInventory(study.projectId, aoi.id);
  const [actView, setActView] = useState<'feasibility' | 'recommendations'>('feasibility');
  const [simulationOverlay, setSimulationOverlay] = useState<SimulationOverlay | null>(null);
  const [constraintOverlay, setConstraintOverlay] = useState<ConstraintOverlay | null>(null);
  const [browsePedestrian, setBrowsePedestrian] = useState(0);
  const showingFeasibility = mode === 'Act' && actView === 'feasibility' && dataMode === 'REAL';
  const [populationOverlap, setPopulationOverlap] = useState<GeoJSON.FeatureCollection | null>(null);
  const mapKey = preferenceKey(identity.subject, study.projectId, aoi.id);
  const preferences = useMemo(() => readPreferences(mapKey), [mapKey]);
  const mapAois = useMemo(() => [aoi], [aoi]);
  const panels = useWorkspacePanels(mapKey);
  const { root, openInspector } = panels;
  const [components, setComponents] = useState<components['schemas']['HotspotComponent'][]>([]);
  const [componentError, setComponentError] = useState('');
  const [componentsLoaded, setComponentsLoaded] = useState(false);
  const [layers, setLayers] = useState<LayerSetting[]>(preferences.layers ?? initialLayers);
  const heat = layers.find(l => l.id === 'lst-raster')!.visible; const qa = layers.find(l => l.id === 'lst-qa')!.visible;
  const ndvi = layers.find(l => l.id === 'vegetation-raster')!.visible; const opticalQa = layers.find(l => l.id === 'vegetation-qa')!.visible;
  const [map, setMap] = useState<LibreMap | null>(null);
  const [understandView, setUnderstandView] = useState<'population' | 'facilities' | 'morphology' | 'vegetation' | 'shadows' | 'pedestrian'>('population');
  const [threeD, setThreeD] = useState(false);
  const showingMorphology = mode === 'Understand' && understandView === 'morphology';
  const showingShadows = mode === 'Understand' && understandView === 'shadows';
  const showingPedestrian = mode === 'Understand' && understandView === 'pedestrian';
  const showingShadowLayers = showingShadows || showingPedestrian;
  const showingVegetation = mode === 'Understand' && understandView === 'vegetation';
  const comparingFacilities = mode === 'Understand' && understandView === 'facilities';
  const facilityComparison = useFacilityComparison(comparingFacilities, population.dataset);
  useFacilityComparisonMap(map, comparingFacilities ? facilityComparison.data : null, s.object);
  const [basemaps, setBasemaps] = useState<Basemap[]>([]); const [basemap, setBasemap] = useState(preferences.basemap ?? 'offline-light'); const [basemapRevision, setBasemapRevision] = useState(0);
  const [basemapError, setBasemapError] = useState('');
  const [category, setCategory] = useState(''); const [choice, setChoice] = useState<FeatureChoice | null>(preferences.feature ?? null);
  const [hits, setHits] = useState<FeatureChoice[]>([]); const [point, setPoint] = useState<[number, number] | null>(null);
  const [proposalHit, setProposalHit] = useState(false); const [proposalPicked, setProposalPicked] = useState(false);
  const [selectedGeometry, setSelectedGeometry] = useState<components['schemas']['UrbanObjectGeometry'] | null>(null);
  const [contextGeometry, setContextGeometry] = useState<components['schemas']['GisContextGeometry'] | null>(null);
  const [contextError, setContextError] = useState('');
  const [layerEvidence, setLayerEvidence] = useState<unknown>(null); const [evidenceLoading, setEvidenceLoading] = useState(false); const [evidenceError, setEvidenceError] = useState(''); const evidenceRead = useRef<AbortController | null>(null);
  useEffect(() => { evidenceRead.current?.abort(); setLayerEvidence(null); setEvidenceError(''); setEvidenceLoading(false); return () => evidenceRead.current?.abort(); }, [s.thermal, s.optical, s.hotspot, s.catalogue]);
  const [temporary, setTemporary] = useState<MapGeometry>(null); const [queryDrawing, setQueryDrawing] = useState(false);
  const morphology = useMorphology(showingMorphology, choice, temporary, population.runId);
  const vegetation = useVegetation(showingVegetation, choice, temporary, population.runId);
  useVegetationMap(map, vegetation.data, layers);
  const shadows = useShadowSimulation(showingShadowLayers, choice, temporary, showingPedestrian);
  useShadowMap(map, shadows.data, layers, threeD);
  usePedestrianMap(map, showingPedestrian ? shadows.data?.pedestrian : undefined, layers);
  const [comparison, setComparison] = useState<'swipe' | 'side' | null>(null);
  const [proposalGeometry, setProposalGeometry] = useState<components['schemas']['Geometry'] | null>(null);
  const [openingProposal, setOpeningProposal] = useState(false); const proposalOpen = useRef<AbortController | null>(null);
  useEffect(() => () => proposalOpen.current?.abort(), []);
  const runs = useMemo(() => ({ thermal: s.thermal, optical: s.optical, cover: s.optical, persistence: s.hotspot, hotspot: s.hotspot, urban: s.catalogue }), [s.thermal, s.optical, s.hotspot, s.catalogue]);
  useEffect(() => { setPopulationOverlap(null); }, [s.thermal, population.runId, aoi.id]);
  const choiceCurrent = choice && runs[choice.kind] === choice.runId ? choice : null;
  useEffect(() => { if (s.object && s.catalogue) setChoice(current => current?.kind === 'urban' && current.id === s.object && current.runId === s.catalogue ? current : { kind: 'urban', id: s.object, runId: s.catalogue }); }, [s.object, s.catalogue]);
  function filterCategory(value: string) { setCategory(value); setLayers(current => current.map(l => l.id === 'urban' ? { ...l, visible: true } : l)); }
  function chooseFeature(value: FeatureChoice) {
    setChoice(value); setProposalPicked(false); openInspector();
    root.current?.querySelector('.study-inspector .study-panel-scroll')?.scrollTo({ top: 0 });
    if (value.kind === 'hotspot') { select({ component: value.id, object: '' }); setMode('Understand'); }
    if (value.kind === 'urban') select({ object: value.id });
  }
  function chooseProposalHit() {
    setProposalPicked(true); openInspector(); study.setQuestion(3); setMode('Act');
    if (!study.canvas?.dirty && s.proposal && proposalGeometry) void openProposal(s.proposal, true);
  }
  usePopulationMap(map, study.projectId, aoi.id, population.dataset, layers, populationOverlap);
  useInterventionMap(map, showingFeasibility ? constraintOverlay : null, layers.find(l => l.id === 'intervention-constraints'));
  useGisMap(map, { projectId: study.projectId, aoiVersionId: aoi.id, runs, category, layers, basemap: basemaps.find(b => b.id === basemap), selected: selectedGeometry as MapGeometry,
    context: showingMorphology || showingVegetation || showingShadowLayers ? null : contextGeometry as unknown as { requested: MapGeometry; supported: MapGeometry } | null, temporary, drawing: queryDrawing || !!study.canvas?.drawing,
    identify: (features, coordinates, proposal) => { setHits(features); setPoint(coordinates); setProposalHit(proposal); if (proposal) chooseProposalHit(); else if (features[0]) chooseFeature(features[0]); } });
  useInterventionSimulationMap(map, showingFeasibility ? simulationOverlay : null, layers, threeD);
  useMorphologyMap(map, study.projectId, aoi.id, s.catalogue, layers, morphology.data, threeD);
  useEffect(() => { writePreferences(mapKey, { basemap, layers, feature: choice }); }, [mapKey, basemap, layers, choice]);
  useEffect(() => {
    if (!map) return;
    if (preferences.camera) map.jumpTo(preferences.camera);
    const save = () => writePreferences(mapKey, { camera: { center: map.getCenter().toArray() as [number, number], zoom: map.getZoom(), bearing: map.getBearing(), pitch: map.getPitch() } });
    map.on('moveend', save); return () => { map.off('moveend', save); };
  }, [map, mapKey, preferences]);
  useEffect(() => { if (study.canvas?.drawing) setQueryDrawing(false); }, [study.canvas?.drawing]);
  useEffect(() => {
    const controller = new AbortController();
    if (!s.proposal) setProposalGeometry(null);
    if (s.proposal) void api.GET('/scenarios/{id}', { signal: controller.signal, params: { path: { id: s.proposal }, query: { projectId: study.projectId, purpose: 'RESEARCH' } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Saved proposal unavailable.');
      if (r.data.definition.selection.aoiVersionId !== aoi.id) throw new Error('Saved proposal belongs to another AOI version.');
      if (!controller.signal.aborted) setProposalGeometry(r.data.definition.proposalGeometry as components['schemas']['Geometry']);
    }).catch(e => { if (!controller.signal.aborted) { setProposalGeometry(null); setContextError(e.message); } });
    return () => controller.abort();
  }, [api, s.proposal, study.projectId, aoi.id]);
  async function openProposal(id: string, preserveMapPick = false) {
    proposalOpen.current?.abort(); const controller = new AbortController(); proposalOpen.current = controller; setOpeningProposal(true); setContextError('');
    try {
      const r = await api.GET('/scenarios/{id}', { signal: controller.signal, params: { path: { id }, query: { projectId: study.projectId, purpose: 'RESEARCH' } } });
      if (controller.signal.aborted) return;
      if (!r.data) throw new Error(r.error?.detail ?? 'Saved proposal unavailable.');
      const version = r.data as components['schemas']['ScenarioVersion']; const saved = version.definition.selection;
      if (saved.projectId !== study.projectId || saved.aoiVersionId !== aoi.id) throw new Error('Proposal study identity mismatch; approved study is unchanged.');
      if (isInterventionVersion(version)) {
        setActView('feasibility'); study.setInterventionDraft(null);
        select({ proposal: id, object: '', thermal: saved.lstRunId ?? '', optical: saved.vegetationRunId ?? '', catalogue: saved.catalogueRunId ?? '' });
      } else {
        setActView('recommendations'); study.setProposalDraft(null);
        select({ proposal: id, object: version.definition.objectId, component: saved.componentId ?? '', thermal: saved.lstRunId ?? '',
          optical: saved.vegetationRunId ?? '', hotspot: saved.hotspotRunId ?? '', catalogue: saved.catalogueRunId ?? '' });
      }
      study.setBuffer(saved.bufferMeters); study.setRestoredProposal(version); study.setProposalRevision(n => n + 1); study.setQuestion(3); setMode('Act'); openInspector(); setQueryDrawing(false);
      const authoritativeGeometry = version.definition.proposalGeometry as components['schemas']['Geometry'];
      setChoice(null); setSelectedGeometry(null); setProposalGeometry(authoritativeGeometry);
      if (!preserveMapPick) { setHits([]); setProposalHit(false); setProposalPicked(false); zoomGeometry(map, authoritativeGeometry as MapGeometry); }
    } catch (e) { if (!controller.signal.aborted) setContextError(e instanceof Error ? e.message : 'Saved proposal unavailable.'); }
    finally { if (!controller.signal.aborted) setOpeningProposal(false); }
  }
  useEffect(() => {
    const c = new AbortController(); setBasemapError('');
    void api.GET('/gis/basemaps', { signal: c.signal, params: { query: { projectId: study.projectId } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Basemap registry unavailable; local fallback active.');
      if (!c.signal.aborted) setBasemaps(r.data.items as Basemap[]);
    }).catch(e => { if (!c.signal.aborted) setBasemapError(e.message); }); return () => c.abort();
  }, [api, study.projectId, basemapRevision]);
  useEffect(() => {
    const c = new AbortController(); setContextGeometry(null); setContextError('');
    if (s.component && s.hotspot) void api.GET('/gis/context-geometry', { signal: c.signal, params: { query: { projectId: study.projectId, aoiVersionId: aoi.id, runId: s.hotspot, componentId: s.component, bufferMeters: study.buffer } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Selected context geometry unavailable.'); if (!c.signal.aborted) setContextGeometry(r.data as components['schemas']['GisContextGeometry']);
    }).catch(e => { if (!c.signal.aborted) setContextError(e.message); }); return () => c.abort();
  }, [api, study.projectId, aoi.id, s.component, s.hotspot, study.buffer]);
  function available(l: LayerSetting) {
    if (l.id.startsWith('pedestrian-')) return showingPedestrian && !!shadows.data?.pedestrian;
    if (l.id.startsWith('shadow-')) return !!shadows.data;
    if (l.id === 'tree-inventory' || l.id === 'canopy-extent') return false;
    if (['mapped-vegetation','vegetation-parks','vegetation-gaps'].includes(l.id)) return !!vegetation.data && (l.id !== 'vegetation-gaps' || vegetation.data.screening.status !== 'UNAVAILABLE');
    if (l.id.startsWith('building-')) return !!s.catalogue && (l.id !== 'building-density' || !!morphology.data);
    if (l.id.startsWith('population-')) return !!population.dataset && (l.id !== 'population-overlap' || (!!s.thermal && !!populationOverlap?.features.length));
    if (l.id.startsWith('is-')) return showingFeasibility && !!simulationOverlay;
    if (l.id === 'intervention-constraints') return showingFeasibility && !!constraintOverlay;
    if (l.id === 'proposal') return !!(study.canvas?.proposalGeometry || proposalGeometry);
    if (l.id.startsWith('lst')) return !!snapshot?.thermal.some(t => t.runId === s.thermal);
    if (l.id.startsWith('vegetation') || l.id === 'cover') return !!snapshot?.vegetation.some(t => t.runId === s.optical);
    if (l.kind) return !!runs[l.kind]; return true;
  }
  function layerSource(l: LayerSetting) {
    if (l.id.startsWith('pedestrian-')) return { algorithm: shadows.data?.pedestrian?.algorithm, source: shadows.data?.source, simulation: shadows.data?.simulation, limitations: shadows.data?.limitations, unavailableReason: shadows.data?.pedestrian ? null : 'OPEN_UNDERSTAND_PEDESTRIAN_SHADING' };
    if (l.id.startsWith('shadow-')) return { algorithm: shadows.data?.algorithm, source: shadows.data?.source, simulation: shadows.data?.simulation, limitations: shadows.data?.limitations, unavailableReason: shadows.data ? null : 'OPEN_UNDERSTAND_SHADOW_SIMULATION' };
    if (['mapped-vegetation','vegetation-parks','vegetation-gaps','tree-inventory','canopy-extent'].includes(l.id)) return { algorithm: 'VEGETATION_PROFILE1.0.0', sources: vegetation.data?.sources, screening: vegetation.data?.screening.thresholds, unavailableReason: l.id === 'tree-inventory' || l.id === 'canopy-extent' ? 'NO_SUITABLE_TREE_CROWN_GEOMETRY_OR_HEIGHT_SOURCE' : vegetation.data ? null : 'OPEN_UNDERSTAND_VEGETATION', inventoryCompleteness: 'UNKNOWN' };
    if (l.id.startsWith('building-')) return { ...snapshot?.catalogues.find(c => c.runId === s.catalogue), algorithm: 'BUILDING_MORPHOLOGY1.0.0', heightReference: 'Source-reported metres above local ground; accuracy/datum unknown', densityCrs: 'EPSG:6933', densityBinMeters: 250 };
    if (l.id.startsWith('population-')) return population.dataset ?? { unavailableReason: 'NO_PUBLISHED_POPULATION_SOURCE' };
    if (l.id.startsWith('lst')) return thermal ?? { unavailableReason: 'NO_EXACT_THERMAL_PUBLICATION_SELECTED' };
    if (l.id.startsWith('vegetation') || l.id === 'cover') return optical ?? { unavailableReason: 'NO_EXACT_OPTICAL_PUBLICATION_SELECTED' };
    if (l.id === 'urban') return snapshot?.catalogues.find(c => c.runId === s.catalogue) ?? { unavailableReason: 'NO_EXACT_CATALOGUE_SELECTED' };
    if (l.id === 'hotspot' || l.id === 'persistence') return snapshot?.hotspots.find(h => h.runId === s.hotspot) ?? { unavailableReason: 'NO_EXACT_PERSISTENCE_PUBLICATION_SELECTED' };
    if (l.id === 'context') return { componentId: s.component, hotspotRunId: s.hotspot, bufferMeters: study.buffer, algorithm: 'SPATIAL_CONTEXT1.0.0', coverage: contextGeometry?.coverage ?? null, nullReason: contextGeometry ? null : 'NO_SUPPORTED_CONTEXT_SELECTED' };
    if (l.id.startsWith('is-')) return { algorithm: simulationOverlay?.result.intervention?.algorithm, source: simulationOverlay?.result.source,
      simulation: simulationOverlay?.result.simulation, limitations: simulationOverlay?.result.limitations };
    if (l.id === 'intervention-constraints') return constraintOverlay ? { ...constraintOverlay.screening.source, algorithmVersion: constraintOverlay.screening.algorithmVersion, limitations: constraintOverlay.screening.limitations } : { unavailableReason: 'SCREEN_A_CANDIDATE_FOOTPRINT' };
    if (l.id === 'proposal') return { proposalVersionId: s.proposal, classification: 'USER_PROPOSAL', scientificBenefit: null, nullReason: 'GEOMETRY_IS_NOT_SHADOW_OR_COOLING', sourceSelection: study.restoredProposal?.definition.selection ?? null };
    return { aoiVersionId: aoi.id, aoiId: aoi.aoiId, version: aoi.version, approval: approvedStudyWindow(snapshot) };
  }
  async function readLayerEvidence(runId: string) {
    evidenceRead.current?.abort(); const controller = new AbortController(); evidenceRead.current = controller; setEvidenceLoading(true); setEvidenceError(''); setLayerEvidence(null);
    try { const r = await api.GET('/runs/{id}/manifest', { signal: controller.signal, params: { path: { id: runId } } }); if (!r.data) throw new Error(r.error?.detail ?? 'Publication evidence unavailable.'); if (!controller.signal.aborted) setLayerEvidence(r.data); }
    catch (e) { if (!controller.signal.aborted) setEvidenceError(e instanceof Error ? e.message : 'Publication evidence unavailable.'); } finally { if (!controller.signal.aborted) setEvidenceLoading(false); }
  }
  async function zoomLayer(layer: LayerSetting) {
    if (layer.id.startsWith('is-')) { zoomGeometry(map, simulationOverlay?.result.supportedGeometry as MapGeometry); return; }
    if (layer.id === 'intervention-constraints') { zoomGeometry(map, constraintOverlay?.screening.proposalGeometry as MapGeometry); return; }
    const kind = layer.kind ?? (layer.id === 'lst-raster' ? 'thermal' : layer.id === 'vegetation-raster' ? 'optical' : null);
    if (!kind) { zoomGeometry(map, (layer.id === 'context' && contextGeometry ? contextGeometry.requested : layer.id === 'proposal' ? study.canvas?.proposalGeometry ?? proposalGeometry : aoi.geometry) as MapGeometry); return; }
    try { const r = await api.GET('/gis/extent', { params: { query: { projectId: study.projectId, aoiVersionId: aoi.id, runId: runs[kind], kind } } }); if (!r.data?.geometry) throw new Error(r.error?.detail ?? r.data?.nullReason ?? 'Layer extent unavailable.'); zoomGeometry(map, r.data.geometry as MapGeometry); } catch (e) { setBasemapError(e instanceof Error ? e.message : 'Layer extent unavailable.'); }
  }
  const [context, setContext] = useState<components['schemas']['SpatialContext'] | null>(null);
  const [search, setSearch] = useState('');
  const thermal = snapshot?.thermal.find(t => t.runId === s.thermal);
  const optical = snapshot?.vegetation.find(t => t.runId === s.optical);
  const heatLayer = useMemo(() => thermal ? { ...thermal, projectId: study.projectId, raster: heat, vector: qa } : null, [thermal, study.projectId, heat, qa]);
  const vegetationLayer = useMemo(() => optical ? { ...optical, projectId: study.projectId, raster: ndvi, vector: opticalQa } : null, [optical, study.projectId, ndvi, opticalQa]);
  useEffect(() => {
    const controller = new AbortController(); setComponents([]); setComponentError(''); setComponentsLoaded(false);
    if (s.hotspot) void api.GET('/hotspots', { signal: controller.signal, params: { query: { projectId: study.projectId, runId: s.hotspot, limit: 100 } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Published hotspots unavailable.');
      if (controller.signal.aborted) return;
      if (r.data.nextCursor) throw new Error('Component list exceeds 100; narrow the published selection.');
      setComponents(r.data.items);
      setComponentsLoaded(true);
    }).catch(e => { if (!controller.signal.aborted) setComponentError(e.message); });
    return () => controller.abort();
  }, [api, study.projectId, s.hotspot]);
  const chooseQuestion = (index: number) => { study.setQuestion(index); if (index === 2 || index === 3) setActView(isInterventionVersion(study.restoredProposal) ? 'feasibility' : 'recommendations'); setMode(index < 2 ? 'Understand' : index < 4 ? 'Act' : 'Impact'); openInspector(); };
  const sourceSelect = (key: 'thermal' | 'optical' | 'hotspot' | 'catalogue', label: string, items: { runId: string }[] | undefined) => <label>{label}<select value={s[key]} onChange={e => select({ [key]: e.target.value })}>
    <option value="">No source selected</option>{s[key] && !items?.some(i => i.runId === s[key]) && <option value={s[key]}>Unavailable saved source · {s[key].slice(0, 8)}</option>}
    {items?.map(item => <option key={item.runId} value={item.runId}>{'summary' in item && typeof item.summary === 'object' && item.summary && 'sourceAcquiredAt' in item.summary ? String(item.summary.sourceAcquiredAt) : item.runId.slice(0, 12)}</option>)}
  </select></label>;
  return <WorkspaceLayout panels={panels} title={<>{aoi.name} <small>v{aoi.version}</small></>} classification={dataMode === 'REAL' ? 'REAL · EXPLORATORY' : 'SYNTHETIC · NOT REAL OBSERVATIONS'}
    mode={mode} question={study.question} onMode={value => { if (value === 'Act' && isInterventionVersion(study.restoredProposal)) setActView('feasibility'); setMode(value); }} onQuestion={chooseQuestion} ready={!!snapshot && !study.loading && !study.error}
    keepInspector={!!study.canvas?.drawing} mapClass={comparison === 'side' ? 'comparison-side' : ''}
    notice={<>{study.loading && <StatusNotice kind="loading" title="Loading authorized study">Preparing published observations and context.</StatusNotice>}{study.error && <StatusNotice kind="error" title="Study unavailable">{study.error} <button onClick={study.refresh}>Retry study loading</button></StatusNotice>}</>}
    layers={<>
        <label>Search layers<input type="search" value={search} onChange={e => setSearch(e.target.value)} /></label>

        <details className="study-sources"><summary>Observations & sources</summary>
        {study.loading && <p role="status">Loading authorized study…</p>}
        <button onClick={study.refresh} disabled={study.loading}>Refresh study inventory</button>
        {sourceSelect('thermal', 'Thermal observation', snapshot?.thermal)}
        {sourceSelect('optical', 'Optical observation', snapshot?.vegetation)}
        {sourceSelect('hotspot', 'Persistence source', snapshot?.hotspots)}
        {sourceSelect('catalogue', 'Urban catalogue', snapshot?.catalogues)}
        </details>
        <label>Population source<select value={population.runId} onChange={e => population.select(e.target.value)}><option value="">No population source selected</option>{population.items.map(item => <option key={item.runId} value={item.runId}>WorldPop {item.product.referenceYear} · {item.runId.slice(0, 8)}</option>)}</select></label>
        {population.loading && <p role="status">Loading population publications…</p>}{population.error && <p role="alert">{population.error}</p>}<button onClick={population.refresh}>Refresh population inventory</button>
        <h4>Analytical layers</h4>
        <GisLayers layers={layers} change={setLayers} available={available} basemaps={basemaps} basemap={basemap} chooseBasemap={setBasemap} search={search} zoom={layer => void zoomLayer(layer)} sourceInfo={layerSource} readEvidence={id => void readLayerEvidence(id)} />
        {evidenceLoading && <p role="status">Loading authorized publication evidence…</p>}{evidenceError && <p role="alert">{evidenceError}</p>}{layerEvidence !== null && <details open><summary>Expert · publication manifest</summary><pre tabIndex={0}>{JSON.stringify(layerEvidence, null, 2)}</pre></details>}
        {basemapError && <p role="alert">{basemapError}<button onClick={() => setBasemapRevision(n => n + 1)}>Retry basemap registry</button></p>}
        <button onClick={() => setBasemap('offline-light')}>Use local fallback</button>
        <BasemapAdmin projectId={study.projectId} refresh={() => setBasemapRevision(n => n + 1)} />
        <label>Map facility category<select value={category} onChange={e => filterCategory(e.target.value)}>{categories.map(c => <option key={c} value={c}>{c || 'All mapped categories'}</option>)}</select></label>
        <GisQueryTools map={map} projectId={study.projectId} aoiVersionId={aoi.id} catalogueRunId={s.catalogue} category={category} onTemporary={setTemporary} onDrawing={setQueryDrawing} drawing={queryDrawing} disabledDrawing={!!study.canvas?.drawing} />
        <h4>Scientific availability</h4><ul className="gis-unavailable">{[['Shadow / shade hours', 'Suitable verified DSM/heights, optical inputs and paired forcing unavailable'], ['Impact / analytical change', 'Approved matched pre/post intervention and control evidence unavailable'], ['Air temperature', 'No published air-temperature map; LST cannot substitute'], ['UTCI', 'Adequate reviewed meteorological/radiation inputs and independent validation unavailable']].map(([name, reason]) => <li key={name}><strong>{name} · UNAVAILABLE</strong><p>{reason}. Scientific values remain null.</p></li>)}</ul>
        <details><summary>Expert · study identity</summary><pre tabIndex={0}>{JSON.stringify({ projectId: study.projectId, aoiVersionId: aoi.id, ...s, bufferMeters: study.buffer }, null, 2)}</pre></details>
    </>}
    map={<>
        <WorkspaceMap aois={mapAois} selected={aoi.aoiId} onSelect={() => {}} drawing={!!study.canvas?.drawing && !queryDrawing} vertices={study.canvas?.vertices ?? []} onVertex={study.canvas?.onVertex ?? (() => {})} heatLayer={heatLayer} vegetationLayer={vegetationLayer} baselineGeometry={study.canvas?.baselineGeometry} proposalGeometry={showingFeasibility && simulationOverlay && !simulationOverlay.proposed ? null : study.canvas ? study.canvas.proposalGeometry : proposalGeometry} previousGeometry={study.canvas?.previousGeometry} autoZoomBaseline={false} basemapId={basemap} onReady={setMap} />
        {comparison && <GisComparison primary={map} aoi={aoi} type={comparison} onClose={() => setComparison(null)} />}
        <MapToolbar fullScreen={() => { if (document.fullscreenElement) void document.exitFullscreen(); else void root.current?.requestFullscreen(); }}>
          {(showingMorphology || showingVegetation || showingShadows || showingFeasibility) && <MorphologyCamera map={map}
            geometry={aoi.geometry as MapGeometry} threeD={threeD} proposal={showingFeasibility} setThreeD={value => {
            setThreeD(value); if (value && !showingFeasibility) setLayers(current => current.map(l => l.id === 'building-heights' ? { ...l, visible: true } : l)); }} />}
          <button disabled={!selectedGeometry} onClick={() => zoomGeometry(map, selectedGeometry as MapGeometry)}>Zoom to feature</button>
          <button onClick={() => setComparison('swipe')}>Swipe</button><button onClick={() => setComparison('side')}>Side by side</button>
          <button onClick={() => { setChoice(null); setSelectedGeometry(null); setHits([]); setProposalHit(false); setProposalPicked(false); setProposalGeometry(null); study.setRestoredProposal(null); study.setProposalDraft(null); study.setInterventionDraft(null); study.setProposalRevision(n => n + 1); select({ component: '', object: '', proposal: '' }); }}>Clear selection</button>
        </MapToolbar>
        <div className="study-map-caption">
          {(heat || qa) && (thermal ? <><strong>Surface temperature · °C</strong><div className="heat-legend" />20 — 65 °C · 100 m<br />{thermal.summary.sourceAcquiredAt}</> : <><strong>No thermal source selected</strong><br />Select a published observation in Layers.</>)}
          {(ndvi || opticalQa) && (optical ? <div><strong>Vegetation · NDVI · unitless</strong><div className="ndvi-legend" />−1 — 1 · analysis {optical.summary.gridMeters} m<br />{optical.summary.sourceAcquiredAt}</div> : <><strong>No optical source selected</strong><br />Select a published observation in Layers.</>)}
          {!heat && !qa && !ndvi && !opticalQa && <><strong>Mapped research context</strong><br />Layer units, dates and legends in Layers.</>}
          {layers.some(l => l.visible && l.id.startsWith('building-')) && <div className="morphology-legend"><strong>Building morphology · OSM / ODbL</strong>{layers.find(l => l.id === 'building-footprints')?.visible && <p>Teal footprints · zoom ≥13</p>}{layers.find(l => l.id === 'building-availability')?.visible && <p><i className="height-known" /> Source height available · <i className="height-unknown" /> Unknown height</p>}{layers.find(l => l.id === 'building-heights')?.visible && <><div className="building-height-legend" /><p>0 · 25 · 100 · 200 · 300 m+<br />Source-reported height · grey: height/base unsupported · flat ground reference</p></>}{layers.find(l => l.id === 'building-density')?.visible && <><div className="building-density-legend" /><p>0 · 50 · 200 · 500+ mapped records/km²<br />250m equal-area display bins; inventory unknown</p></>}<p>Unknown heights stay footprints. © OpenStreetMap contributors / ODbL · completeness UNKNOWN.</p></div>}
          {population.dataset && layers.some(l => l.visible && l.id.startsWith('population-')) && <div><strong>WorldPop2020 · estimated population</strong><div className="population-legend" />{layers.filter(l => l.visible && l.id.startsWith('population-')).map(l => <p key={l.id}>{l.legend}</p>)}<p>{(population.dataset.summary.validCoverageFraction * 100).toFixed(2)}% AOI population coverage · 3arcsec native · no extrapolation</p><span>WorldPop/CIESIN2018 · DOI10.5258/SOTON/WP00645 · local visualization only</span></div>}
          {showingFeasibility && simulationOverlay && <div className="shadow-map-label">
            <strong>MODELLED · PARTIAL · LOCAL RESEARCH</strong>
            <p>{simulationOverlay.proposed ? 'Proposed preview · slate baseline, lavender proposed, teal additional' : 'Baseline preview · supported building shadows'}</p>
            {simulationOverlay.proposed && <p>Ochre: assumed plane · dark teal: additional modelled shaded paths</p>}
          </div>}
          {showingFeasibility && !simulationOverlay && constraintOverlay && layers.find(l => l.id === 'intervention-constraints')?.visible && <div className="shadow-map-label">
            <strong>Candidate constraints · local research</strong><p>Blue-grey: mapped context · rust: conflicts · amber: overlap for site review.</p>
          </div>}
          {showingPedestrian && <div className="shadow-map-label pedestrian-map-label"><strong>MODELLED · PARTIAL · LOCAL RESEARCH</strong>
            <p>Pedestrian shading · {shadows.data?.simulation?.localTime ?? 'Selected time'} · {shadows.zone}</p>
            <p>Solid teal: modelled shaded · dashed brown: unresolved · blue: mapped lines</p>
            <span>© OpenStreetMap contributors / ODbL</span></div>}
          {showingShadows && <div className="shadow-map-label"><strong>MODELLED · PARTIAL · LOCAL RESEARCH</strong><p>Modelled shadow from supported buildings</p><p>{shadows.date} · {String(Math.floor(shadows.minutes / 60)).padStart(2,'0')}:{String(shadows.minutes % 60).padStart(2,'0')} · {shadows.zone} · {shadows.busy ? 'Calculating; geometry cleared' : shadows.data?.status ?? 'Unavailable'}</p><p>Purple: projected ground shadows · teal: eligible · grey: unknown height · amber: excluded base. Unmodelled areas UNKNOWN.</p></div>}<span>Research only · independent validation not performed</span><span>{basemaps.find(b => b.id === basemap)?.attribution ?? 'THERMA local fallback'}{layers.find(l => l.id === 'urban')?.visible ? ' · © OpenStreetMap contributors / ODbL · retained context' : ''}</span></div>
    </>}
    inspector={<>
        {mode === 'Act' && dataMode === 'REAL' && <label>Act workspace<select value={actView} onChange={e => setActView(e.target.value as typeof actView)}>
          <option value="feasibility">Intervention feasibility</option><option value="recommendations">Mapped recommendations and proposals</option>
        </select></label>}
        {showingFeasibility && <>
          {isInterventionVersion(study.restoredProposal) && <button onClick={() => {
            study.setRestoredProposal(null); study.setInterventionDraft(null); select({ proposal: '' }); study.setProposalRevision(n => n + 1);
          }}>Start another candidate</button>}
          <InterventionFeasibility key={study.proposalRevision} map={map} initialVersion={isInterventionVersion(study.restoredProposal) ? study.restoredProposal : undefined}
            canWrite={canWrite && !openingProposal} segment={selectedGeometry?.type === 'LineString' || selectedGeometry?.type === 'MultiLineString' ? choiceCurrent : null}
            browseSegments={() => { filterCategory('PEDESTRIAN_PATH'); setBrowsePedestrian(value => value + 1); }}
            populationRunId={population.runId} setOverlay={setConstraintOverlay} temporary={temporary}
            facility={choiceCurrent?.kind === 'urban' ? choiceCurrent : null} setSimulationOverlay={setSimulationOverlay} />
        </>}
        {mode === 'Understand' && <><label>Understand analysis<select value={understandView} onChange={e => { setUnderstandView(e.target.value as typeof understandView); if (e.target.value === 'pedestrian') {
          setLayers(current => current.map(l => l.id.startsWith('pedestrian-') || ['shadow-projected', 'shadow-eligible', 'shadow-unknown', 'shadow-excluded'].includes(l.id) ? { ...l, visible: true }
            : ['lst-raster', 'lst-qa', 'hotspot', 'persistence', 'vegetation-raster', 'vegetation-qa', 'cover', 'mapped-vegetation', 'vegetation-parks', 'vegetation-gaps', 'population-overlap'].includes(l.id) ? { ...l, visible: false } : l));
        } if (e.target.value === 'shadows') { setLayers(current => current.map(l => ['shadow-projected','shadow-eligible','shadow-unknown','shadow-excluded','building-heights'].includes(l.id) ? { ...l, visible: true } : ['lst-raster','lst-qa','hotspot','persistence','vegetation-raster','mapped-vegetation','vegetation-parks','vegetation-gaps','population-overlap'].includes(l.id) ? { ...l, visible: false } : l)); } if (e.target.value === 'vegetation') { setLayers(current => current.map(l => ['mapped-vegetation','vegetation-parks','vegetation-raster'].includes(l.id) ? { ...l, visible: true } : l)); } if (e.target.value === 'morphology') { setLayers(current => current.map(l => l.id === 'building-footprints' ? { ...l, visible: true } : l)); } if (e.target.value === 'facilities') { if (!study.buffer) study.setBuffer(100); filterCategory(category); } }}><option value="population">Population context</option><option value="facilities">Facility comparison</option><option value="morphology">Urban morphology</option><option value="vegetation">Vegetation</option><option value="shadows">Shadow simulation</option><option value="pedestrian">Pedestrian shading</option></select></label>{(showingMorphology || showingVegetation || showingShadows) && <FeatureInspector projectId={study.projectId} aoiVersionId={aoi.id} choice={choiceCurrent} onGeometry={setSelectedGeometry} morphology={showingMorphology || showingShadows} />}{showingPedestrian && <PedestrianShadingPanel state={shadows} map={map} choice={choiceCurrent} choose={chooseFeature} />}{showingShadows && <ShadowSimulationPanel state={shadows} map={map} choose={chooseFeature} />}{showingMorphology && <UrbanMorphologyPanel state={morphology} map={map} choice={choiceCurrent} choose={chooseFeature} populationAvailable={!!population.dataset} />}{showingVegetation && <VegetationPanel state={vegetation} map={map} choose={chooseFeature} populationAvailable={!!population.dataset} />}{comparingFacilities && <FacilityComparisonPanel map={map} dataset={population.dataset} choice={choiceCurrent} choose={chooseFeature} category={category} onCategory={filterCategory} state={facilityComparison} />}</>}
        {point && <p>Identified WGS84 {point[0].toFixed(6)}, {point[1].toFixed(6)} · {hits.length + Number(proposalHit)} overlapping candidates (maximum20)</p>}
        {hits.length + Number(proposalHit) > 1 && <label>Overlapping features<select value={proposalPicked ? 'proposal' : choice ? `${choice.kind}:${choice.id}` : ''} onChange={e => { if (e.target.value === 'proposal') chooseProposalHit(); else { const hit = hits.find(h => `${h.kind}:${h.id}` === e.target.value); if (hit) chooseFeature(hit); } }}>{proposalHit && <option value="proposal">USER PROPOSAL · {s.proposal || 'unsaved draft'}</option>}{hits.map(h => <option key={`${h.kind}:${h.id}`} value={`${h.kind}:${h.id}`}>{h.kind} · {h.id}</option>)}</select></label>}
        {choice && !choiceCurrent && <p role="status">Selected feature belongs to another source. Choose a feature in the current publication explicitly.</p>}
        {!showingMorphology && !showingVegetation && !showingShadows && <FeatureInspector projectId={study.projectId} aoiVersionId={aoi.id} choice={choiceCurrent} onGeometry={setSelectedGeometry} />}
        {!comparingFacilities && !showingMorphology && !showingVegetation && <FeatureTable projectId={study.projectId} aoiVersionId={aoi.id} runs={runs} choose={chooseFeature} selected={choiceCurrent} category={category} onCategory={filterCategory} openRequest={showingFeasibility ? browsePedestrian : 0} />}
        <ProposalCatalogue projectId={study.projectId} aoiVersionId={aoi.id} choose={id => void openProposal(id)} selectedVersion={s.proposal} />
        <ResearchExports comparisonRestricted={showingFeasibility || isInterventionVersion(study.restoredProposal) || showingShadowLayers || layers.some(l => l.visible && (l.id.startsWith('shadow-') || l.id.startsWith('pedestrian-'))) || showingVegetation || layers.some(l => l.visible && ['mapped-vegetation','vegetation-parks','vegetation-gaps'].includes(l.id)) || showingMorphology || (comparingFacilities && !!population.dataset && study.facilities.length > 0)} populationRunId={population.runId} map={map} basemap={basemap} layers={layers} feature={choiceCurrent} />
        {proposalGeometry && <p role="status">Selected proposal {s.proposal} · USER PROPOSAL geometry · footprint is not shadow or cooling.</p>}
        {openingProposal && <p role="status">Opening selected saved proposal; previous editing controls are temporarily disabled…</p>}
        {contextError && <p role="alert">{contextError}</p>}
        {contextGeometry && <p role="status">Context geometry · {study.buffer} m · {contextGeometry.coverage === null ? 'Coverage unavailable' : `${(contextGeometry.coverage * 100).toFixed(1)}% supported`} · dashed requested boundary, cyan clipped support.</p>}
        {mode === 'Explore' && <><p>Published observations and mapped context for this exact study.</p><div className="study-stats"><div><strong>{snapshot?.thermal.length ?? '—'}</strong><span>published thermal</span></div><div><strong>{thermal?.summary.validCells ?? '—'}</strong><span>valid LST cells</span></div><div><strong>{snapshot?.catalogues.find(c => c.runId === s.catalogue)?.summary.objectCount ?? '—'}</strong><span>mapped objects</span></div><div><strong>{componentsLoaded ? components.length : '—'}</strong><span>exploratory hotspots</span></div></div>
          <p>{thermal ? `${(thermal.summary.acceptedGridAreaFraction * 100).toFixed(1)}% accepted thermal support` : 'Thermal coverage unavailable: no selected publication'} · review PENDING</p>
          <p>{approvedStudyWindow(snapshot)} Published acquisitions below use actual timestamps.</p><GisDashboard onCategory={filterCategory} /></>}
        {mode === 'Understand' && understandView === 'population' && <PopulationPanel dataset={population.dataset} choice={choiceCurrent} temporary={temporary} onOverlap={setPopulationOverlap} />}
        <h4>Published hotspots</h4>{componentError && <p role="alert">{componentError}</p>}{componentsLoaded && components.length === 0 && <p>No exploratory components in this exact publication.</p>}{!s.hotspot && <p>No persistence publication selected.</p>}
        <div className="study-feature-list">{components.map((c, i) => <button key={c.component_id} aria-pressed={s.component === c.component_id} onClick={() => chooseFeature({ kind: 'hotspot', runId: s.hotspot, id: c.component_id })}><span>Hotspot {i + 1}</span><small>{c.cell_ids.length} cells · {c.area_m2.toLocaleString()} m² · {c.component_id.slice(0, 8)}</small></button>)}</div>
        {s.component && !components.some(c => c.component_id === s.component) && <p role="status">Selected hotspot unavailable in this publication. Choose an available feature explicitly.</p>}
        {!showingFeasibility && mode !== 'Explore' && !showingMorphology && !showingVegetation && <><label>Context buffer<select value={study.buffer} onChange={e => study.setBuffer(Number(e.target.value) as 0 | 100 | 300 | 500)}>{[0, 100, 300, 500].map(n => <option key={n} value={n}>{n ? `${n} m` : 'Direct intersection'}</option>)}</select></label><StudyAnalysis canWrite={canWrite && !openingProposal} components={components} onContext={setContext} /></>}
        {context && mode === 'Understand' && <p>{(context.coverage.withinRetainedAOIFraction * 100).toFixed(1)}% of requested context supported inside retained AOI.</p>}
        {mode === 'Data & Science' && <Suspense fallback={<p role="status">Opening Data Studio…</p>}><DataStudio projectId={study.projectId} aoiVersionId={aoi.id} dataMode={dataMode} canWrite={canWrite} onBusy={() => {}} /></Suspense>}
    </>}
    timeline={<GisTimeline />} />;
}
