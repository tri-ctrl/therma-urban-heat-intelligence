import { useEffect, useMemo, useState } from 'react';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import type { components } from './api/generated';
type Catalogue = import('openapi-typescript-helpers').Readable<components['schemas']['ScenarioCatalogue']>;
export function ProposalCatalogue({ projectId, aoiVersionId, choose, selectedVersion }: { projectId: string; aoiVersionId: string; selectedVersion?: string; choose: (id: string, geometry: components['schemas']['Geometry']) => void }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [open, setOpen] = useState(false); const [data, setData] = useState<Catalogue | null>(null); const [error, setError] = useState(''); const [cursor, setCursor] = useState(''); const [revision, setRevision] = useState(0);
  useEffect(() => {
    const c = new AbortController(); setData(null); setError('');
    if (open) void api.GET('/scenarios', { signal: c.signal, params: { query: { projectId, aoiVersionId, cursor, limit: 25 } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Saved proposals unavailable.'); if (!c.signal.aborted) setData(r.data);
    }).catch(e => { if (!c.signal.aborted) setError(e.message); }); return () => c.abort();
  }, [api, projectId, aoiVersionId, open, cursor, revision, selectedVersion]);
  return <details className="gis-table" onToggle={e => setOpen(e.currentTarget.open)}><summary>Saved proposal geometries</summary><p>USER PROPOSAL · latest immutable versions · predecessor comparison remains available when reopened. Footprint is not shadow or cooling.</p>
    <button onClick={() => setRevision(n => n + 1)}>Refresh saved proposals</button>
    {error ? <p role="alert">{error}</p> : !data ? <p role="status">Loading bounded proposal catalogue…</p> : <>
      {!data.items.length && <p>No saved proposals in this exact study.</p>}
      <div className="study-feature-list">{data.items.map(row => <button key={row.id} aria-pressed={row.id === selectedVersion} onClick={() => choose(row.id, row.geometry as components['schemas']['Geometry'])}>Proposal {row.scenarioId.slice(0, 8)} · v{row.version}<small>{row.ruleId} · {row.proposalAreaM2.toFixed(1)} m² · {row.createdAt.slice(0, 10)}</small></button>)}</div>
      <div className="gis-row"><button disabled={!cursor} onClick={() => setCursor('')}>First proposal page</button><button disabled={!data.nextCursor} onClick={() => setCursor(data.nextCursor!)}>Next proposal page</button></div>
    </>}
  </details>;
}
