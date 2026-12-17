import { lazy, Suspense, useEffect, useMemo, useState } from 'react';
import { useStudy } from './StudyContext';
import { createThermaClient } from './api/client';
import { accessToken, identity } from './identity';
import { isInterventionVersion } from './intervention';
import type { components } from './api/generated';
const Recommendations = lazy(() => import('./Recommendations').then(m => ({ default: m.Recommendations })));
const ImpactPanel = lazy(() => import('./ImpactPanel').then(m => ({ default: m.ImpactPanel })));
const ReportPanel = lazy(() => import('./ReportPanel').then(m => ({ default: m.ReportPanel })));
const ValidationPanel = lazy(() => import('./ValidationPanel').then(m => ({ default: m.ValidationPanel })));
const ScenarioCanvas = lazy(() => import('./ScenarioCanvas').then(m => ({ default: m.ScenarioCanvas })));
type Profile = components['schemas']['HeatProfile'];
export function StudyAnalysis({ canWrite, components: componentOptions, onContext }: { canWrite: boolean; components: components['schemas']['HotspotComponent'][]; onContext?: (context: Profile['context'] | null) => void }) {
  const study = useStudy(); const { projectId, aoiVersionId, selection: s, buffer, question, mode } = study;
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [profile, setProfile] = useState<Profile | null>(null); const [error, setError] = useState(''); const [loading, setLoading] = useState(false); const [revision, setRevision] = useState(0);
  const analysisKey = JSON.stringify([identity.subject, projectId, aoiVersionId, s.hotspot, s.catalogue, s.component, s.thermal, s.optical, buffer, '1.0.0']);
  const cached = study.analysis?.key === analysisKey ? study.analysis : null;
  const selection = { projectId, aoiVersionId, hotspotRunId: s.hotspot, catalogueRunId: s.catalogue, componentId: s.component, lstRunId: s.thermal, vegetationRunId: s.optical, bufferMeters: buffer };
  const legacyProposal = isInterventionVersion(study.restoredProposal) ? null : study.restoredProposal;
  const proposalScope = legacyProposal?.definition.selection;
  const proposalMatches = !proposalScope || (proposalScope.lstRunId === s.thermal && proposalScope.vegetationRunId === s.optical && proposalScope.hotspotRunId === s.hotspot && proposalScope.catalogueRunId === s.catalogue && proposalScope.componentId === s.component && proposalScope.bufferMeters === buffer && legacyProposal?.definition.objectId === s.object);
  useEffect(() => {
    const controller = new AbortController(); setProfile(null); setError(''); onContext?.(null);
    if (!s.component || !s.thermal || !s.optical || !s.hotspot || !s.catalogue || mode !== 'Understand') { setLoading(false); return; }
    if (cached && Date.now() - cached.at < 30000 && revision === 0) { setProfile(cached.data.profile); onContext?.(cached.data.profile.context); setLoading(false); return; }
    setLoading(true);
    void api.GET('/study/analysis', { signal: controller.signal, params: { query: { ...selection, purpose: 'RESEARCH' } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Selected profile unavailable. Retry.');
      if (!controller.signal.aborted) { setProfile(r.data.profile); study.cacheAnalysis(analysisKey, r.data); onContext?.(r.data.profile.context); }
    }).catch(e => { if (!controller.signal.aborted) setError(e.message); }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [api, projectId, aoiVersionId, s.component, s.thermal, s.optical, s.hotspot, s.catalogue, buffer, mode, revision, onContext]);
  if (!s.component) return <p>Select a published hotspot on the map or in the hotspot list to open linked research.</p>;
  if (!s.thermal || !s.optical || !s.hotspot || !s.catalogue) return <p role="status">Hotspot research unavailable: select exact published thermal, optical, persistence and catalogue sources. Missing inputs are not substituted.</p>;
  return <Suspense fallback={<p role="status">Opening research panel…</p>}>
    {mode === 'Understand' && <section aria-label="Selected hotspot profile"><h3>{question === 1 ? 'Who is affected?' : 'Why is it hot?'}</h3>
      <p>EXPLORATORY · Review PENDING · Independent validation NOT_PERFORMED</p>
      {loading && <p role="status">Loading selected hotspot profile…</p>}{error && <p role="alert">{error}</p>}
      <button onClick={() => setRevision(n => n + 1)} disabled={loading}>Refresh hotspot profile</button>
      {profile && <><dl><dt>Observed LST · area-weighted mean</dt><dd>{profile.thermal.areaWeightedMean?.toFixed(2) ?? `Unavailable: ${profile.thermal.nullReason}`} °C</dd><dt>Thermal acquisition</dt><dd>{profile.thermal.sourceAcquiredAt}</dd><dt>Observed NDVI · unitless</dt><dd>{profile.vegetation.areaWeightedMean?.toFixed(3) ?? `Unavailable: ${profile.vegetation.nullReason}`}</dd><dt>Optical acquisition · independent date</dt><dd>{profile.vegetation.sourceAcquiredAt}</dd><dt>Nearby mapped objects</dt><dd>{profile.context.objectCount} · occupancy/completeness unknown</dd><dt>Canopy</dt><dd>Unavailable: {profile.historicalLandCover.canopyMissingReason}</dd></dl>
        <table><caption>Clipped mapped context · {buffer} m · category overlap allowed</caption><thead><tr><th>Category</th><th>Objects</th><th>Area m²</th></tr></thead><tbody>{profile.context.categories.map(c => <tr key={c.category}><th>{c.category}</th><td>{c.objectCount}</td><td>{c.unionAreaM2.toFixed(1)}</td></tr>)}</tbody></table>
        {cached && question === 0 && <p>Vegetation–heat relationship unavailable: {cached.data.diagnosis.vegetationHeatAssociation.nullReason}. Predictive model requires held-out evidence.</p>}
        {cached && question === 1 && <p>Persistence-based population exposure remains unavailable under DRAFT comparability. Use the separate single-date population analysis above. Occupancy unavailable: {cached.data.exposure.occupancy.nullReason}.</p>}
        <p>WorldCover 2021 historical context. Thermal and optical dates are separate; paired inference disabled. Spatial co-occurrence does not establish cause. LST is not air temperature or UTCI.</p>
        <details><summary>Expert · profile evidence and limitations</summary><pre tabIndex={0}>{JSON.stringify(profile, null, 2)}</pre></details></>}
    </section>}
    {mode === 'Act' && (legacyProposal ? <>{!proposalMatches && <p role="status">The saved proposal retains a different immutable source/component/object/buffer selection. Reopen it from the catalogue to restore that baseline before editing; the displayed observation remains your explicit choice.</p>}<button onClick={() => { study.setRestoredProposal(null); study.setProposalDraft(null); study.select({ proposal: '' }); }}>Start another proposal</button><ScenarioCanvas key={`${legacyProposal.id}:${study.proposalRevision}`} selection={legacyProposal.definition.selection} candidate={legacyProposal.sourceEvidence.candidate} initialVersion={legacyProposal} canWrite={canWrite && proposalMatches && (legacyProposal.latestVersion == null || legacyProposal.version === legacyProposal.latestVersion)} /></> : <Recommendations {...selection} canWrite={canWrite} selectedObject={s.object || undefined} />)}
    {mode === 'Impact' && <ImpactPanel selection={selection} observations={study.snapshot?.thermal.map(t => ({ runId: t.runId, date: t.summary.sourceAcquiredAt })) ?? []} controls={componentOptions} />}
    {mode === 'Data & Science' && <><ValidationPanel selection={selection} /><ReportPanel selection={selection} /></>}
  </Suspense>;
}
