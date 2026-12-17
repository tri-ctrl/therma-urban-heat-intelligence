import { useEffect, useMemo, useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { FindingEvidence } from './FindingEvidence';
import { ScenarioCanvas } from './ScenarioCanvas';
import { parseObjectGeometry } from './geometry';
import { useOptionalStudy, proposalSelectionKey } from './StudyContext';
type Screening = components['schemas']['RecommendationScreening'];
export type ScreeningSelection = {
  projectId: string; aoiVersionId: string; hotspotRunId: string; catalogueRunId: string;
  componentId: string; lstRunId: string; vegetationRunId: string; bufferMeters: number;
};
export function Recommendations(props: ScreeningSelection & { canWrite?: boolean; selectedObject?: string }) {
  const study = useOptionalStudy();
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [result, setResult] = useState<Screening | null>(null);
  const [rules, setRules] = useState<{ id: string; title: string }[]>([]);
  const [rule, setRule] = useState('');
  const [cursor, setCursor] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);
  const [draft, setDraft] = useState<components['schemas']['ScreeningCandidate'] | null>(null);
  const { projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, lstRunId, vegetationRunId, bufferMeters } = props;
  useEffect(() => {
    setCursor('');
    const retained = study?.proposalDraft;
    setDraft(retained && !retained.versionId && retained.selectionKey === proposalSelectionKey(props) && (!props.selectedObject || retained.candidate.sourceObject.id === props.selectedObject) ? retained.candidate : null);
  }, [projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, lstRunId, vegetationRunId, bufferMeters, props.selectedObject]);
  useEffect(() => {
    const controller = new AbortController(); setResult(null); setError(''); setLoading(true);
    void api.GET('/hotspots/{id}/recommendations', { signal: controller.signal, params: {
      path: { id: componentId }, query: { projectId, aoiVersionId, hotspotRunId, catalogueRunId, lstRunId, vegetationRunId,
        bufferMeters: bufferMeters as 0 | 100 | 300 | 500, ruleSetVersion: '1.0.0', ruleIds: rule, limit: 20,
        ...(cursor ? { cursor } : {}), ...(props.selectedObject ? { objectId: props.selectedObject } : {}), purpose: 'RESEARCH' },
    } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Candidate screening unavailable. Retry the connection.');
      const data = { ...r.data, candidates: r.data.candidates.map(c => ({ ...c, sourceObject: { ...c.sourceObject, geometry: parseObjectGeometry(c.sourceObject.geometry) } })) };
      if (!controller.signal.aborted) { setResult(data); setRules(data.ruleSet.configuration.rules); }
    }).catch(e => { if (!controller.signal.aborted) setError(e.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [api, projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, lstRunId, vegetationRunId, bufferMeters, rule, cursor, refresh, props.selectedObject]);
  return <section className="heat-layers" aria-label="Candidate screening">
    <h3>What can we change?</h3>
    <p>EXPLORATORY · Candidate screening only · Rule review PENDING · Independent validation NOT_PERFORMED. Site feasibility remains unassessed.</p>
    <p>Save a proposal before changing study sources or context; unsaved candidate drafts belong to the current selection.</p>
    <label>Screening rule<select value={rule} onChange={e => { setRule(e.target.value); setCursor(''); setDraft(null); study?.setProposalDraft(null); }}>
      <option value="">All screening rules</option>{rules.map(r => <option key={r.id} value={r.id}>{r.title}</option>)}
    </select></label>
    <button disabled={loading} onClick={() => setRefresh(n => n + 1)}>Refresh candidate screening</button>
    {loading && <p role="status">Loading mapped-object candidates…</p>}
    {error && <p role="alert">{error}</p>}
    {result && <>
      <p>Component {result.componentId.slice(0, 12)} · {bufferMeters} m context · rules {result.ruleSet.configuration.version}. Source completeness UNKNOWN.</p>
      {result.candidates.length === 0 && <p>No mapped candidate matches on this page. Missing OSM records do not establish absence or lack of need.</p>}
      {result.candidates.map(c => <article className="card" key={c.id} aria-label={`${c.title} · ${c.sourceObject.sourceId}`}>
        <h4>{c.title}</h4><p>{c.sourceObject.sourceId} · {c.ruleId} · REQUIRES_CHECKS</p>
        <p>{c.rationale}. Object {c.sourceObject.id}; clipped area {c.sourceObject.clippedAreaM2.toFixed(1)} m²; clipped path {c.sourceObject.clippedLengthM.toFixed(1)} m.</p>
        <p>Feasibility unavailable: {c.feasibility.nullReason}</p>
        <details><summary>Required checks and assumptions</summary>
          <ul>{c.requiredChecks.map(check => <li key={check.id}>{check.id}: UNKNOWN · {check.nullReason}. Required source: {check.requiredSource}</li>)}</ul>
          <ul>{[...c.additionalChecks, ...c.assumptions].map((a, i) => <li key={i}>{a}</li>)}</ul>
          <p>Water (litre/day): unavailable · {c.waterAssumption.nullReason}. Maintenance: unavailable · {c.maintenanceAssumption.nullReason}.</p>
          <p>Temperature reduction: unavailable · {c.temperatureReduction.nullReason}.</p>
        </details>
        <FindingEvidence label={`candidate ${c.ruleId} ${c.sourceObject.sourceId}`} sourceEvidence={{ candidate: c, ruleSet: result.ruleSet, context: result.sourceProfile.context.coverage }} product={result.product} />
        {props.canWrite && <button onClick={() => { setDraft(c); study?.select({ object: c.sourceObject.id, proposal: '' }); }}>Create scenario for {c.sourceObject.sourceId} · {c.ruleId}</button>}
      </article>)}
      <div className="form-row">
        <button disabled={!cursor || loading} onClick={() => setCursor('')}>First candidate page</button>
        <button disabled={!result.nextCursor || loading} onClick={() => setCursor(result.nextCursor!)}>Next candidate page</button>
      </div>
      <details><summary>Screening evidence and limitations</summary>
        <ul>{[...result.limitations, ...result.product.limitations].map((l, i) => <li key={i}>{l}</li>)}</ul>
        <pre tabIndex={0} aria-label="Candidate screening evidence">{JSON.stringify(result, null, 2)}</pre>
      </details>
    </>}
    {draft && <><button onClick={() => { setDraft(null); study?.setProposalDraft(null); }}>Close Intervention Canvas</button><ScenarioCanvas key={draft.id} selection={{ projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, lstRunId, vegetationRunId, bufferMeters }} candidate={draft} /></>}
  </section>;
}
