import { useEffect, useMemo, useState } from 'react';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { useStudy } from './StudyContext';
import type { components } from './api/generated';
type Stats = import('openapi-typescript-helpers').Readable<components['schemas']['GisStatistics']>;
export function GisDashboard({ onCategory }: { onCategory: (category: string) => void }) {
  const study = useStudy(); const api = useMemo(() => createThermaClient(accessToken), []);
  const [kind, setKind] = useState<'thermal' | 'optical' | 'urban'>('thermal'); const [opened, setOpened] = useState(false);
  const [data, setData] = useState<Stats | null>(null); const [error, setError] = useState(''); const [revision, setRevision] = useState(0);
  const runId = kind === 'thermal' ? study.selection.thermal : kind === 'optical' ? study.selection.optical : study.selection.catalogue;
  useEffect(() => {
    const c = new AbortController(); setData(null); setError('');
    if (opened && runId) void api.GET('/gis/statistics', { signal: c.signal, params: { query: { projectId: study.projectId, aoiVersionId: study.aoiVersionId, runId, kind } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Selected descriptive statistics unavailable.'); if (!c.signal.aborted) setData(r.data);
    }).catch(e => { if (!c.signal.aborted) setError(e.message); }); return () => c.abort();
  }, [api, opened, study.projectId, study.aoiVersionId, runId, kind, revision]);
  const maximum = Math.max(1, ...(data?.items.map(item => Number(item.count)) ?? []));
  return <details onToggle={e => setOpened(e.currentTarget.open)} className="gis-dashboard"><summary>Study distributions · exact selected source</summary>
    <label>Distribution layer<select value={kind} onChange={e => setKind(e.target.value as typeof kind)}><option value="thermal">LST distribution</option><option value="optical">NDVI distribution</option><option value="urban">Mapped category counts</option></select></label>
    {!runId ? <p>No selected source.</p> : error ? <p role="alert">{error}<button onClick={() => setRevision(n => n + 1)}>Retry distribution</button></p> : !data ? <p role="status">Loading descriptive source statistics…</p> : <>
      <p>{data.unit} · source {data.runId.slice(0, 8)} · EXPLORATORY. Category memberships overlap; no occupancy or scientific trend inferred.</p>
      {data.summary && <p>Valid cells {String(data.summary.valid)} / {String(data.summary.total)}. Mean {data.summary.mean == null ? 'Unavailable: no valid values' : Number(data.summary.mean).toFixed(3)} · {data.unit}</p>}
      <table><caption>{kind === 'urban' ? 'Mapped object categories' : `Fixed domain ${data.domain?.join('…')} · under/overflow retained`}</caption><thead><tr><th>Category / bin</th><th>Count</th></tr></thead><tbody>{data.items.map((item, i) => <tr key={i}><th>{kind === 'urban' ? <button onClick={() => onCategory(String(item.category))}>{String(item.category)}</button> : String(item.bucket)}</th><td><div className="gis-bar" style={{ width: `${Number(item.count) / maximum * 100}%` }} />{String(item.count)}</td></tr>)}</tbody></table>
      {kind !== 'urban' && <p>Bins1–9 partition the fixed domain equally. Bin0 is below domain; bin10 is at or above the maximum. Missing cells are excluded, never zero-filled.</p>}
    </>}
  </details>;
}
