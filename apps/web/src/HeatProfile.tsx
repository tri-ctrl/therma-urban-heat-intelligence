import { useEffect, useMemo, useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { HeatDiagnosis } from './HeatDiagnosis';
import { ExposureSummary } from './ExposureSummary';
import { FindingEvidence } from './FindingEvidence';
import { Recommendations } from './Recommendations';
import { ImpactPanel } from './ImpactPanel';
import { ValidationPanel } from './ValidationPanel';
import { ReportPanel } from './ReportPanel';
type Profile = components['schemas']['HeatProfile'];
function required<T>(r: { data?: T; error?: { detail?: string } }): T {
  if (!r.data) throw new Error(r.error?.detail ?? 'Selected hotspot profile unavailable. Retry the connection.');
  return r.data;
}
export function HeatProfile({ projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, bufferMeters, canWrite = false, controlOptions = [] }: {
  projectId: string; aoiVersionId: string; hotspotRunId: string; catalogueRunId: string; componentId: string; bufferMeters: number;
  canWrite?: boolean;
  controlOptions?: { component_id: string }[];
}) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [sources, setSources] = useState({ thermal: '', vegetation: '' });
  const [observations,setObservations] = useState<{runId:string;date:string}[]>([]);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true; setSources({ thermal: '', vegetation: '' }); setProfile(null); setError(''); setLoading(true);
    void Promise.all([
      api.GET('/tiles/layers', { params: { query: { projectId, aoiVersionId } } }),
      api.GET('/vegetation/layers', { params: { query: { projectId, aoiVersionId } } }),
    ]).then(([t,v]) => {
      const thermal = required(t).items[0]?.runId, vegetation = required(v).items[0]?.runId;
      if (!thermal || !vegetation) throw new Error('Profile unavailable: published thermal and vegetation evidence are required.');
      if (active) { setSources({ thermal, vegetation });setObservations(required(t).items.map(layer=>({runId:layer.runId,date:layer.summary.sourceAcquiredAt}))); }
    }).catch(e => { if (active) { setError(e.message); setLoading(false); } });
    return () => { active = false; };
  }, [api, projectId, aoiVersionId, refresh]);
  useEffect(() => {
    let active = true; setProfile(null);
    if (sources.thermal && sources.vegetation) {
      setLoading(true); setError('');
      void api.GET('/heat-profiles', { params: { query: { projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, bufferMeters: bufferMeters as 0 | 100 | 300 | 500, lstRunId: sources.thermal, vegetationRunId: sources.vegetation, purpose: 'RESEARCH' } } })
        .then(r => { const data=required(r); if (active) setProfile(data); })
        .catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    }
    return () => { active = false; };
  }, [api, sources, projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, bufferMeters]);
  return <section className="heat-layers" aria-label="Selected hotspot profile">
    <h3>Selected hotspot profile</h3>
    <p>EXPLORATORY · Review PENDING · Independent validation NOT_PERFORMED. Separate observation dates; paired inference disabled.</p>
    <button disabled={loading} onClick={() => setRefresh(n=>n+1)}>Refresh hotspot profile</button>
    {loading && <p role="status">Loading selected hotspot profile…</p>}
    {error && <p role="alert">{error}</p>}
    {profile && <>
      <p>Component {profile.componentId.slice(0,12)} · {profile.persistence.cellCount} cells · minimum {profile.persistence.minimumValidDates ?? 'unknown'} valid dates.</p>
      <dl>
        <dt>Observed LST · area-weighted mean (°C)</dt><dd>{profile.thermal.areaWeightedMean === null ? `Unavailable: ${profile.thermal.nullReason}` : profile.thermal.areaWeightedMean.toFixed(2)} · source {profile.thermal.sourceAcquiredAt} · {profile.thermal.validCells}/{profile.thermal.matchedCells} accepted cells</dd>
        <dt>NDVI · area-weighted mean (unitless)</dt><dd>{profile.vegetation.areaWeightedMean === null ? `Unavailable: ${profile.vegetation.nullReason}` : profile.vegetation.areaWeightedMean.toFixed(3)} · source {profile.vegetation.sourceAcquiredAt} · {profile.vegetation.validCells}/{profile.vegetation.matchedCells} accepted cells</dd>
        <dt>Canopy fraction</dt><dd>Unavailable: {profile.historicalLandCover.canopyMissingReason}</dd>
        <dt>Nearby mapped context · {bufferMeters} m buffer</dt><dd>{profile.context.objectCount} distinct records; completeness unknown, occupancy unknown</dd>
      </dl>
      <FindingEvidence label="profile LST" sourceEvidence={profile.thermal} product={profile.product} runIds={[profile.thermal.sourceRunId]} />
      <FindingEvidence label="profile NDVI" sourceEvidence={profile.vegetation} product={profile.product} runIds={[profile.vegetation.sourceRunId]} />
      <FindingEvidence label="sampled-date persistence" sourceEvidence={profile.persistence} product={profile.product} runIds={[hotspotRunId]} />
      <FindingEvidence label="historical land cover and missing canopy" sourceEvidence={profile.historicalLandCover} product={profile.product} runIds={[sources.vegetation]} />
      <p>Surface temperature is not air temperature or UTCI. WorldCover 2021 is historical context; OSM 2026 is not contemporaneous with the 2023 observations.</p>
      <details><summary>Profile evidence and limitations</summary><ul>{profile.product.limitations.map((l,i)=><li key={i}>{l}</li>)}</ul><pre tabIndex={0} aria-label="Hotspot profile evidence">{JSON.stringify(profile,null,2)}</pre></details>
      <HeatDiagnosis key={`${refresh}:${componentId}`} projectId={projectId} aoiVersionId={aoiVersionId} hotspotRunId={hotspotRunId} catalogueRunId={catalogueRunId} componentId={componentId} bufferMeters={bufferMeters} lstRunId={sources.thermal} vegetationRunId={sources.vegetation} />
      <ExposureSummary key={`exposure:${refresh}:${componentId}`} projectId={projectId} aoiVersionId={aoiVersionId} hotspotRunId={hotspotRunId} catalogueRunId={catalogueRunId} componentId={componentId} bufferMeters={bufferMeters} lstRunId={sources.thermal} vegetationRunId={sources.vegetation} />
      <Recommendations canWrite={canWrite} key={`recommendations:${refresh}:${componentId}:${bufferMeters}`} projectId={projectId} aoiVersionId={aoiVersionId} hotspotRunId={hotspotRunId} catalogueRunId={catalogueRunId} componentId={componentId} bufferMeters={bufferMeters} lstRunId={sources.thermal} vegetationRunId={sources.vegetation} />
      <ImpactPanel key={`impact:${componentId}:${bufferMeters}`} selection={{projectId,aoiVersionId,hotspotRunId,catalogueRunId,componentId,bufferMeters,lstRunId:sources.thermal,vegetationRunId:sources.vegetation}} observations={observations} controls={controlOptions} />
      <ValidationPanel key={`validation:${componentId}:${bufferMeters}`} selection={{projectId,aoiVersionId,hotspotRunId,catalogueRunId,componentId,bufferMeters,lstRunId:sources.thermal,vegetationRunId:sources.vegetation}} />
      <ReportPanel key={`report:${componentId}:${bufferMeters}`} selection={{projectId,aoiVersionId,hotspotRunId,catalogueRunId,componentId,bufferMeters,lstRunId:sources.thermal,vegetationRunId:sources.vegetation}} />
    </>}
  </section>;
}
