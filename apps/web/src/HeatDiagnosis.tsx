import { useEffect, useMemo, useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { FindingEvidence } from './FindingEvidence';
type Diagnosis = components['schemas']['HeatDiagnosis'];
export function HeatDiagnosis(props: {
  projectId: string; aoiVersionId: string; hotspotRunId: string; catalogueRunId: string;
  componentId: string; lstRunId: string; vegetationRunId: string; bufferMeters: number;
}) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [result, setResult] = useState<Diagnosis | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const { projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, lstRunId, vegetationRunId, bufferMeters } = props;
  useEffect(() => {
    let active = true; setResult(null); setError(''); setLoading(true);
    void api.GET('/heat-diagnoses', { params: { query: { projectId, aoiVersionId, hotspotRunId, catalogueRunId,
      componentId, lstRunId, vegetationRunId, bufferMeters: bufferMeters as 0 | 100 | 300 | 500, purpose: 'RESEARCH' } } })
      .then(r => {
        const data = r.data;
        if (!data) throw new Error(r.error?.detail ?? 'Heat diagnosis unavailable. Retry the connection.');
        if (active) setResult(data);
      }).catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [api, projectId, aoiVersionId, hotspotRunId, catalogueRunId, componentId, lstRunId, vegetationRunId, bufferMeters, refresh]);
  return <section className="heat-layers" aria-label="Heat diagnosis">
    <h3>Why is this place hot?</h3>
    <p>EXPLORATORY · Review PENDING · Independent validation NOT_PERFORMED. Evidence describes this place; thermal causes remain unestablished.</p>
    <button disabled={loading} onClick={() => setRefresh(n => n + 1)}>Refresh heat diagnosis</button>
    {loading && <p role="status">Loading heat diagnosis…</p>}
    {error && <p role="alert">{error}</p>}
    {result && <>
      <p>Component {result.componentId.slice(0, 12)} · observed surface conditions and mapped context</p>
      <dl>
        {result.findings.map(f => <div key={f.kind}>
          <dt>{f.kind === 'thermal' ? 'Observed LST (°C)' : 'Observed NDVI (unitless)'}</dt>
          <dd>{f.value === null ? `Unavailable: ${f.nullReason}` : f.value.toFixed(f.kind === 'thermal' ? 2 : 3)} · source {f.sourceEvidence.sourceAcquiredAt}
            <FindingEvidence label={`diagnosis ${f.kind}`} sourceEvidence={f} product={result.product} runIds={[f.sourceEvidence.sourceRunId]} />
          </dd>
        </div>)}
        <dt>Mapped spatial association</dt>
        <dd>{result.mappedContextAssociation.mappedObjectCount === null
          ? `Unavailable: ${result.mappedContextAssociation.nullReason}`
          : `${result.mappedContextAssociation.mappedObjectCount} distinct mapped objects intersect the ${bufferMeters} m hotspot context. Source completeness and occupancy are unknown.`}</dd>
        <dt>Vegetation and heat relationship</dt><dd>Unavailable: {result.vegetationHeatAssociation.nullReason}</dd>
        <dt>Predictive driver model</dt><dd>Unavailable: suitable paired training and held-out evidence are required.</dd>
      </dl>
      <FindingEvidence label="mapped spatial association" sourceEvidence={result.mappedContextAssociation} product={result.product} runIds={[hotspotRunId, catalogueRunId]} />
      <FindingEvidence label="unavailable vegetation relationship and driver model" sourceEvidence={{ association: result.vegetationHeatAssociation, model: result.predictiveModel, missingEvidence: result.missingEvidence }} product={result.product} />
      <p>Spatial co-occurrence does not identify thermal drivers or cooling. Distinct observation dates remain separate; historical cover cannot establish current surface classes.</p>
      <details><summary>Diagnosis evidence and missing inputs</summary>
        <ul>{result.missingEvidence.map((e, i) => <li key={i}>{e}</li>)}</ul>
        <ul>{result.product.limitations.map((e, i) => <li key={i}>{e}</li>)}</ul>
        <pre tabIndex={0} aria-label="Heat diagnosis evidence">{JSON.stringify(result, null, 2)}</pre>
      </details>
    </>}
  </section>;
}
