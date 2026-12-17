import { useEffect, useMemo, useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { FindingEvidence } from './FindingEvidence';
type Exposure = components['schemas']['ExposureSummary'];
export function ExposureSummary(props: {
  projectId: string; aoiVersionId: string; hotspotRunId: string; catalogueRunId: string;
  componentId: string; lstRunId: string; vegetationRunId: string; bufferMeters: number;
}) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [result, setResult] = useState<Exposure | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const { projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, lstRunId, vegetationRunId, bufferMeters } = props;
  useEffect(() => {
    let active = true; setResult(null); setError(''); setLoading(true);
    void api.GET('/exposure-summaries', { params: { query: { projectId, aoiVersionId, hotspotRunId, catalogueRunId,
      componentId, lstRunId, vegetationRunId, bufferMeters: bufferMeters as 0 | 100 | 300 | 500, purpose: 'RESEARCH' } } })
      .then(r => { const data = r.data; if (!data) throw new Error(r.error?.detail ?? 'Exposure indicators unavailable. Retry the connection.'); if (active) setResult(data); })
      .catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [api, projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, lstRunId, vegetationRunId, bufferMeters, refresh]);
  return <section className="heat-layers" aria-label="Exposure indicators">
    <h3>Who may be affected?</h3>
    <p>EXPLORATORY · Mapped facilities and residential population proxy availability. Actual occupancy is unknown.</p>
    <button disabled={loading} onClick={() => setRefresh(n => n + 1)}>Refresh exposure indicators</button>
    {loading && <p role="status">Loading exposure indicators…</p>}
    {error && <p role="alert">{error}</p>}
    {result && <>
      <p>Component {result.componentId.slice(0, 12)} · {bufferMeters} m context · source completeness UNKNOWN</p>
      <dl>
        {result.facilityIndicators.map(f => <div key={f.category}>
          <dt>{f.category.replaceAll('_', ' ')} · mapped source records</dt>
          <dd>{f.mappedObjectCount === null ? `Unavailable: ${f.nullReason}` : f.mappedObjectCount}{f.unionLengthM === null ? '' : ` · union path length ${f.unionLengthM.toFixed(1)} m`}
            <FindingEvidence label={`mapped ${f.category}`} sourceEvidence={{ indicator: f, context: result.contextEvidence }} product={result.product} runIds={[hotspotRunId, catalogueRunId]} />
          </dd>
        </div>)}
        <dt>Residential population proxy (persons)</dt><dd>Unavailable: {result.residentialPopulationProxy.nullReason}</dd>
        <dt>Actual occupancy and person-hours</dt><dd>Unknown; no time-specific observations or approved heat threshold are available.</dd>
      </dl>
      <FindingEvidence label="population availability and unknown occupancy" sourceEvidence={{ population: result.residentialPopulationProxy, occupancy: result.occupancy, personHours: result.personHours }} product={result.product} />
      <p>Mapped zero is not confirmed absence. 2026 facilities cannot establish 2023 occupancy. These indicators are not personal heat risk.</p>
      <details><summary>Exposure evidence and limitations</summary>
        <ul>{[...result.limitations, ...result.product.limitations].map((l, i) => <li key={i}>{l}</li>)}</ul>
        <pre tabIndex={0} aria-label="Exposure indicator evidence">{JSON.stringify(result, null, 2)}</pre>
      </details>
    </>}
  </section>;
}
