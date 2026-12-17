import { useEffect, useMemo, useRef, useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
type Product = components['schemas']['AnalyticalProduct'];

/** Evidence maturity, sampling uncertainty and scientific validation stay separate. */
export function FindingEvidence({ label, sourceEvidence, product, runIds }: {
  label: string; sourceEvidence: unknown; product: Product; runIds?: string[];
}) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const controller = useRef<AbortController | null>(null);
  const [manifest, setManifest] = useState<unknown>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  useEffect(() => () => controller.current?.abort(), [product, sourceEvidence]);
  const sources = (product.provenance ?? []).filter(p => !runIds || runIds.includes(p.runId));
  async function inspect(runId: string) {
    controller.current?.abort(); const request = new AbortController(); controller.current = request;
    setLoading(true); setError(''); setManifest(null);
    try {
      const r = await api.GET('/runs/{id}/manifest', { params: { path: { id: runId } }, signal: request.signal });
      if (!r.data) throw new Error(r.error?.detail ?? 'Source manifest unavailable. Select its button to retry.');
      if (!request.signal.aborted) setManifest(r.data);
    } catch (e) { if (!request.signal.aborted) setError(e instanceof Error ? e.message : 'Source manifest unavailable. Retry.'); }
    finally { if (!request.signal.aborted) setLoading(false); }
  }
  return <details className="finding-evidence">
    <summary>Evidence for {label}</summary>
    <p>Maturity {product.state} · Review {product.reviewStatus} · Independent validation {product.independentValidation}</p>
    <p>Uncertainty is not fully quantified. Sampling intervals and methodology agreement do not establish statistical confidence or scientific validation.</p>
    {!sources.length && <p>Source lineage unavailable for this finding.</p>}
    {sources.map(s => <div key={s.runId}>
      <p>Run {s.runId} · manifest SHA-256 {s.manifestSha256}</p>
      <button onClick={() => void inspect(s.runId)}>Read source manifest {s.runId.slice(0, 12)}</button>
    </div>)}
    {loading && <p role="status">Loading source manifest…</p>}
    {error && <p role="alert">{error}</p>}
    {manifest !== null && <pre tabIndex={0} aria-label={`Source manifest for ${label}`}>{JSON.stringify(manifest, null, 2)}</pre>}
    <pre tabIndex={0} aria-label={`Evidence and limitations for ${label}`}>{JSON.stringify({ sourceEvidence, product }, null, 2)}</pre>
  </details>;
}
