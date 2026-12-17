import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useOptionalStudy, proposalSelectionKey } from './StudyContext';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { parseGeometry } from './geometry';
import { WorkspaceMap } from './WorkspaceMap';
import { FindingEvidence } from './FindingEvidence';
import { PriorityPanel } from './PriorityPanel';
import type { ScreeningSelection } from './Recommendations';
import { interventionLabels, type InterventionType, type InterventionOrigin, type InterventionVersion } from './intervention';
type Candidate = components['schemas']['ScreeningCandidate'];
type Version = components['schemas']['ScenarioVersion'];
type SavedVersion = Pick<Version, 'id' | 'version' | 'proposalAreaM2' | 'status' | 'product'> & { evidence: unknown };
type Availability = components['schemas']['ScenarioAvailability'];
type Parameters = components['schemas']['ScenarioParameters'];
type Comparison = Pick<components['schemas']['ScenarioComparison'], 'metricCrs' | 'geometry' | 'cost' | 'shadeBenefit' | 'temperatureReduction' | 'product'> & { evidence: unknown };
const emptyParameters: Parameters = { matureHeightM: null, crownDiameterM: null, seasonalTransmissivity: null,
  growthHorizonYears: null, irrigationLitresPerDay: null, assumedCostAed: null, costDate: null, costSource: null, timeUtc: null,
  costQuantity: null, unitCostAed: null, costUnit: null };
const numericFields = [
  ['matureHeightM', 'Assumed mature height (m)'], ['crownDiameterM', 'Assumed crown diameter (m)'],
  ['seasonalTransmissivity', 'Assumed seasonal transmissivity (0–1)'], ['growthHorizonYears', 'Assumed growth horizon (years)'],
  ['irrigationLitresPerDay', 'Assumed irrigation (litre/day)'], ['assumedCostAed', 'Assumed total cost (AED)'],
  ['costQuantity', 'Assumed cost quantity'], ['unitCostAed', 'Assumed unit cost (AED)'],
] as const;
const noAois: components['schemas']['AoiVersion'][] = [];
const noSelection = () => {};

type Geometry = components['schemas']['Geometry'];
type Simulation = components['schemas']['InterventionSimulationDefinition'];
type CandidateTools = {
  simulation?: Simulation; setSimulation: (value?: Simulation) => void;
  geometry: Geometry | null; drawing: boolean; busy: boolean; dirty: boolean;
  setFootprint: (geometry: Geometry, origin: InterventionOrigin) => void;
};
type Props = { canWrite?: boolean } & (
  { selection: ScreeningSelection; candidate: Candidate; initialVersion?: components['schemas']['LegacyScenarioVersion']; intervention?: never; tools?: never } |
  { selection: InterventionVersion['definition']['selection']; candidate?: never; initialVersion?: InterventionVersion;
    intervention: { type: InterventionType; origin: InterventionOrigin | null; setOrigin: (origin: InterventionOrigin) => void };
    tools: (editor: CandidateTools) => ReactNode }
);

export function ScenarioCanvas(props: Props) {
  const { selection, candidate, initialVersion, intervention, canWrite = true } = props;
  const study = useOptionalStudy();
  const api = useMemo(() => createThermaClient(accessToken), []);
  const original = candidate?.sourceObject.geometry;
  const selectionKey = proposalSelectionKey(selection);
  const draftKey = JSON.stringify([selectionKey, candidate?.id ?? 'intervention', initialVersion?.id ?? '']);
  const draft = intervention ? study?.interventionDraft : study?.proposalDraft;
  const retained = draft?.key === draftKey ? draft : null;
  const maxVertices = intervention ? 255 : 1000;
  const [geometry, setGeometry] = useState(retained?.geometry ?? JSON.stringify(initialVersion?.definition.proposalGeometry ?? (original?.type === 'Polygon' || original?.type === 'MultiPolygon' ? original : { type: 'Polygon', coordinates: [] }), null, 2));
  const [simulation, setSimulation] = useState<Simulation | undefined>(
    retained && intervention ? (retained as import('./StudyContext').InterventionDraft).simulation
      : props.intervention ? props.initialVersion?.definition.interventionSimulation : undefined);
  const [parameters, setParameters] = useState<Parameters>(retained?.parameters ?? initialVersion?.definition.parameters ?? { ...emptyParameters });
  const [vertices, setVertices] = useState<[number, number][]>(retained?.vertices ?? []);
  const [drawing, setDrawing] = useState(retained?.drawing ?? false);
  const [longitude, setLongitude] = useState(''); const [latitude, setLatitude] = useState('');
  const [saved, setSaved] = useState<SavedVersion | null>(initialVersion ? { ...initialVersion, evidence: initialVersion } : null);
  const [execution, setExecution] = useState<Availability | null>(null);
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [versionComparison, setVersionComparison] = useState<components['schemas']['ProposalVersionComparison'] | null>(null);
  const [dirty, setDirty] = useState(retained?.dirty ?? !initialVersion);
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const proposal = useMemo(() => { try { return parseGeometry(JSON.parse(geometry)); } catch { return null; } }, [geometry]);
  function changed() { setDirty(true); setExecution(null); setComparison(null); setVersionComparison(null); setError(''); }
  const addVertex = useCallback((p: [number, number]) => { setVertices(v => v.length < maxVertices ? [...v, p] : v); setDirty(true); setExecution(null); setComparison(null); setVersionComparison(null); setError(''); }, [maxVertices]);
  const retainDraft = study?.setProposalDraft;
  const retainIntervention = study?.setInterventionDraft;
  const interventionType = intervention?.type;
  const origin = intervention?.origin ?? null;
  const [simulationType, setSimulationType] = useState(interventionType);
  if (interventionType !== simulationType) {
    setSimulationType(interventionType);
    setSimulation(undefined);
    setDirty(true);
  }
  useEffect(() => {
    const versionId = (interventionType ? saved?.id : initialVersion?.id) ?? '';
    const key = interventionType ? JSON.stringify([selectionKey,'intervention',versionId]) : draftKey;
    const state = { key, selectionKey, versionId, geometry, parameters, vertices, drawing, dirty };
    if (candidate) retainDraft?.({ ...state, candidate });
    if (interventionType) retainIntervention?.({ ...state, type: interventionType, origin, simulation });
  }, [retainDraft, retainIntervention, draftKey, selectionKey, initialVersion?.id, saved?.id, candidate, interventionType, origin, simulation, geometry, parameters, vertices, drawing, dirty]);
  const publishCanvas = study?.setCanvas;
  useEffect(() => { publishCanvas?.({ drawing, dirty, vertices, onVertex: addVertex, baselineGeometry: original, proposalGeometry: proposal, previousGeometry: versionComparison?.first.definition.proposalGeometry }); }, [publishCanvas, drawing, dirty, vertices, addVertex, original, proposal, versionComparison]);
  useEffect(() => () => publishCanvas?.(null), [publishCanvas]);
  async function save() {
    setBusy(true); setError(''); setExecution(null); setComparison(null);
    try {
      const proposalGeometry = parseGeometry(JSON.parse(geometry));
      const predecessorVersionId = saved?.id ?? null;
      const { projectId, aoiVersionId, catalogueRunId, lstRunId, vegetationRunId } = selection;
      const body: components['schemas']['ScenarioDraftRequest'] | components['schemas']['InterventionDraftRequest'] = props.intervention
        ? { selection: { projectId, aoiVersionId, catalogueRunId, lstRunId, vegetationRunId, bufferMeters: 0 }, interventionType: props.intervention.type, origin: props.intervention.origin, proposalGeometry, parameters, predecessorVersionId,
            ...(simulation ? { interventionSimulation: { context: simulation.context, assumptions: simulation.assumptions } } : {}) }
        : { selection: { ...props.selection, bufferMeters: props.selection.bufferMeters as 0 | 100 | 300 | 500 }, objectId: props.candidate.sourceObject.id,
            ruleId: props.candidate.ruleId, ruleSetVersion: '1.0.0' as const, proposalGeometry, parameters, predecessorVersionId };
      const r = await api.POST('/scenarios', { body });
      if (!r.data) throw new Error(r.error?.detail ?? 'Scenario save failed. Retry.');
      setSaved({ id: r.data.id, version: r.data.version, proposalAreaM2: r.data.proposalAreaM2, status: r.data.status, product: r.data.product, evidence: r.data });
      setDirty(false);
      study?.select({ proposal: r.data.id });
      study?.setRestoredProposal(r.data as Version);
    } catch (e) { setError(e instanceof Error ? e.message : 'Scenario save failed. Retry.'); }
    finally { setBusy(false); }
  }
  async function compare() {
    if (!saved || dirty) return;
    setBusy(true); setError(''); setComparison(null);
    try {
      const r = await api.GET('/scenarios/{id}/comparison', { params: { path: { id: saved.id }, query: { projectId: selection.projectId, purpose: 'RESEARCH' } } });
      if (!r.data) throw new Error(r.error?.detail ?? 'Scenario comparison unavailable. Retry.');
      setComparison({ ...r.data, evidence: r.data });
    } catch (e) { setError(e instanceof Error ? e.message : 'Scenario comparison unavailable. Retry.'); }
    finally { setBusy(false); }
  }
  async function run() {
    if (!saved || dirty) return;
    setBusy(true); setError(''); setExecution(null);
    try {
      const r = await api.POST('/scenarios/{id}/simulate', { params: { path: { id: saved.id }, query: { projectId: selection.projectId, purpose: 'RESEARCH' } } });
      if (!r.data) throw new Error(r.error?.detail ?? 'Scenario input check failed. Retry.');
      if (!('shadow' in r.data)) throw new Error('Legacy scenario input check is unavailable.');
      setExecution(r.data);
    } catch (e) { setError(e instanceof Error ? e.message : 'Scenario input check failed. Retry.'); }
    finally { setBusy(false); }
  }
  async function compareVersions() {
    const version = saved?.evidence as Version | undefined;
    if (!version?.predecessorVersionId) return;
    setBusy(true); setError('');
    try {
      const r = await api.GET('/scenarios/{id}/versions/{other}/comparison', { params: { path: { id: version.predecessorVersionId, other: version.id }, query: { projectId: selection.projectId, purpose: 'RESEARCH' } } });
      if (!r.data) throw new Error(r.error?.detail ?? 'Proposal version comparison unavailable.'); setVersionComparison(r.data as components['schemas']['ProposalVersionComparison']);
    } catch (e) { setError(e instanceof Error ? e.message : 'Proposal version comparison unavailable.'); } finally { setBusy(false); }
  }
  const coordinateValid = longitude.trim() !== '' && latitude.trim() !== '' && Number.isFinite(Number(longitude)) && Number.isFinite(Number(latitude)) && Math.abs(Number(longitude)) <= 180 && Math.abs(Number(latitude)) <= 90;
  function replaceFromSegment(footprint: Geometry, selectedOrigin: InterventionOrigin) {
    intervention?.setOrigin(selectedOrigin);
    setGeometry(JSON.stringify(footprint, null, 2));
    setDrawing(false); setVertices([]); changed();
  }
  return <section className="heat-layers" aria-label="Intervention Canvas">
    <h3>Intervention Canvas</h3>
    <p>REAL project · USER PROPOSAL · EXPLORATORY · {intervention ? interventionLabels[intervention.type] : candidate.title + ' · ' + candidate.sourceObject.sourceId}. Source review PENDING; independent validation NOT_PERFORMED.</p>
    <p>Geometry and parameters are editable assumptions. Missing values stay unknown.</p>
    <fieldset disabled={busy || !canWrite}>
      <legend>Proposal geometry and assumptions</legend>
      {study ? <p>The primary study map displays baseline and proposal geometry. Draw there or use the coordinate and GeoJSON editors below.</p> : <WorkspaceMap aois={noAois} selected={null} onSelect={noSelection} drawing={drawing} vertices={vertices} onVertex={addVertex} baselineGeometry={original} proposalGeometry={proposal} intervention />}
      <div className="form-row">
        <button onClick={() => { changed(); setDrawing(true); setVertices([]); setGeometry(JSON.stringify({ type: 'Polygon', coordinates: [] }, null, 2)); }}>Draw proposal polygon</button>
        <button disabled={!drawing || !vertices.length} onClick={() => { setVertices(v => v.slice(0, -1)); changed(); }}>Undo proposal vertex</button>
      </div>
      <label>Proposal longitude<input type="number" step="any" min="-180" max="180" value={longitude} onChange={e => setLongitude(e.target.value)} /></label>
      <label>Proposal latitude<input type="number" step="any" min="-90" max="90" value={latitude} onChange={e => setLatitude(e.target.value)} /></label>
      <button disabled={!drawing || !coordinateValid || vertices.length >= maxVertices} onClick={() => addVertex([Number(longitude), Number(latitude)])}>Add proposal vertex</button>
      <p role="status">Proposal vertices: {vertices.length}{drawing ? ' · Drawing; close the polygon before saving.' : ''}</p>
      <button disabled={!drawing || vertices.length < 3} onClick={() => { setGeometry(JSON.stringify({ type: 'Polygon', coordinates: [[...vertices, vertices[0]]] }, null, 2)); setDrawing(false); changed(); }}>Close proposal polygon</button>
      <label>Proposal geometry (GeoJSON)<textarea rows={8} value={geometry} onChange={e => { setGeometry(e.target.value); setDrawing(false); setVertices([]); changed(); }} /></label>
      {!proposal && <p>Proposal geometry incomplete or invalid. Use closed WGS84 Polygon or MultiPolygon coordinates within the selected AOI.</p>}
      <details><summary>Accessible proposal coordinate table</summary>
        <pre tabIndex={0} aria-label="Proposal coordinates">{proposal ? JSON.stringify(proposal.coordinates, null, 2) : 'Unavailable: proposal geometry incomplete'}</pre>
        {original && <pre tabIndex={0} aria-label="Retained baseline object geometry">{JSON.stringify(original, null, 2)}</pre>}
      </details>
      {!intervention && <>{numericFields.map(([name, label]) => <label key={name}>{label}<input type="number" step="any" min="0" value={parameters[name] ?? ''} onChange={e => { setParameters(p => ({ ...p, [name]: e.target.value === '' ? null : Number(e.target.value) })); changed(); }} /></label>)}
      <label>Scenario time (ISO with UTC or offset)<input value={parameters.timeUtc ?? ''} placeholder="YYYY-MM-DDTHH:mm:ssZ" onChange={e => { setParameters(p => ({ ...p, timeUtc: e.target.value || null })); changed(); }} /></label>
      <label>Cost assumption date<input type="date" value={parameters.costDate ?? ''} onChange={e => { setParameters(p => ({ ...p, costDate: e.target.value || null })); changed(); }} /></label>
      <label>Cost assumption source<input maxLength={500} value={parameters.costSource ?? ''} onChange={e => { setParameters(p => ({ ...p, costSource: e.target.value || null })); changed(); }} /></label>
      <label>Assumed cost quantity unit<select value={parameters.costUnit ?? ''} onChange={e => { setParameters(p => ({ ...p, costUnit: (e.target.value || null) as Parameters['costUnit'] })); changed(); }}>
        <option value="">Unknown</option><option value="m2">m²</option><option value="m">m</option><option value="item">item</option></select></label>
      <p>Comparison cost uses quantity × unit cost with date and source. The separate total assumption is retained as entered.</p>
      <p>Blank parameters are null, never zero. User assumptions do not establish actual heights, canopy, forcing, costs or feasibility.</p>
      </>}
      {!intervention && <>
        <button disabled={!proposal || drawing || !dirty} onClick={() => void save()}>Save proposal version</button>
        <button disabled={!saved || dirty || drawing} onClick={() => void run()}>Run scenario screening</button>
        <button disabled={!saved || dirty || drawing} onClick={() => void compare()}>Compare saved proposal</button>
      </>}
    </fieldset>
    {props.tools?.({ geometry: proposal, drawing, busy, dirty, simulation, setSimulation: value => { setSimulation(value); changed(); },
      setFootprint: replaceFromSegment })}
    {intervention && <button disabled={!proposal || drawing || !dirty || busy || !canWrite}
      onClick={() => void save()}>Save proposal version</button>}
    {busy && <p role="status">Saving or reading proposal evidence…</p>}
    {error && <p role="alert">{error}</p>}
    {dirty && <p role="status">{intervention ? 'Unsaved proposal changes.' : 'Unsaved proposal. Save before explicitly running screening.'}</p>}
    {saved && <>
      <p>Saved proposal v{saved.version} · {saved.proposalAreaM2.toFixed(1)} m² · {saved.status}. Baseline evidence and earlier versions are preserved.</p>
      <FindingEvidence label="saved scenario proposal" sourceEvidence={saved.evidence} product={saved.product} />
      <button disabled={busy || dirty || !(saved.evidence as Version).predecessorVersionId} onClick={() => void compareVersions()}>Compare with previous proposal version</button>
    </>}
    {versionComparison && <section aria-label="Immutable proposal version comparison"><h4>Proposal v{versionComparison.first.version} → v{versionComparison.second.version}</h4><p>Geometry only · EPSG:32640 · teal: previous footprint; sand: current proposal. These are user assumptions, not shadow or cooling.</p><dl>{Object.entries(versionComparison.geometry).map(([key,value]) => <div key={key}><dt>{key} · m²</dt><dd>{value.toFixed(2)}</dd></div>)}</dl><p>Temperature reduction unavailable: {versionComparison.temperatureReduction.nullReason}. Shade unavailable: {versionComparison.shadeBenefit.nullReason}.</p><details><summary>Version assumptions and evidence</summary><pre>{JSON.stringify(versionComparison, null, 2)}</pre></details></section>}
    {execution && <div role="status"><p>Scenario execution unavailable: {execution.shadow.nullReason}. No scientific job was started.</p>
      <p>Temperature reduction unavailable: {execution.temperatureReduction.nullReason}.</p>
      {execution.solarPosition ? <p>MODELLED geometric solar position · {execution.solarPosition.timeUtc} · elevation {execution.solarPosition.elevationDegrees.toFixed(2)}° · azimuth {execution.solarPosition.azimuthDegrees.toFixed(2)}° clockwise from north · {execution.solarPosition.status}. Scenario time is assumed; this is not irradiance or measured weather.</p>
        : <p>Solar position unavailable: {execution.solarNullReason}.</p>}
      {execution.shadeHours && <p>Shade hours unavailable: {execution.shadeHours.nullReason}.</p>}
      <ul>{execution.missingInputs.map(reason => <li key={reason}>{reason}</li>)}</ul>
      {execution.requiredSources && <details><summary>Required shadow data sources</summary><ul>{execution.requiredSources.map(source => <li key={source}>{source}</li>)}</ul></details>}
      <FindingEvidence label="scenario execution availability" sourceEvidence={execution} product={execution.product} />
    </div>}
    {comparison && <section aria-label="Scenario comparison">
      <h4>Footprint and assumed cost comparison</h4><p>EXPLORATORY · Geometry only · {comparison.metricCrs}. Retained mapped baseline and user proposal are separate evidence.</p>
      <table><caption>Footprint areas, m²; these are not shaded areas</caption><thead><tr><th scope="col">Measure</th><th scope="col">m²</th></tr></thead><tbody>
        {([['Mapped baseline', comparison.geometry.baselineAreaM2], ['Proposal', comparison.geometry.proposalAreaM2], ['Overlap', comparison.geometry.overlapAreaM2], ['Union', comparison.geometry.unionAreaM2], ['Added footprint', comparison.geometry.addedFootprintM2]] as const).map(([label,value]) => <tr key={label}><th scope="row">{label}</th><td>{value.toFixed(1)}</td></tr>)}
      </tbody></table>
      <p>{comparison.cost.value === null ? `Cost unavailable: ${comparison.cost.nullReason}` : `USER ASSUMED cost: ${comparison.cost.value.toFixed(2)} AED`}</p>
      <ul>{comparison.cost.missingInputs.map(reason => <li key={reason}>{reason}</li>)}</ul>
      <p>{comparison.cost.limitation}</p><p>Shade benefit unavailable: {comparison.shadeBenefit.nullReason}. Temperature reduction unavailable: {comparison.temperatureReduction.nullReason}.</p>
      <FindingEvidence label="scenario footprint and cost comparison" sourceEvidence={comparison.evidence} product={comparison.product} />
    </section>}
    {!intervention && saved && !dirty && <PriorityPanel key={saved.id} projectId={selection.projectId} versionId={saved.id} />}
  </section>;
}
