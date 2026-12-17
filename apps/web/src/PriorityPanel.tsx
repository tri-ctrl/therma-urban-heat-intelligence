import { useMemo, useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { FindingEvidence } from './FindingEvidence';
type Result = Pick<components['schemas']['PriorityEvaluation'],'candidates' | 'sensitivity' | 'product' | 'metricDefinitions' | 'limitations'> & { evidence: unknown };
export function PriorityPanel({ projectId, versionId }: { projectId: string; versionId: string }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [weights,setWeights] = useState({ heat:'0.40',exposure:'0.35',feasibility:'0.25' });
  const [additional,setAdditional] = useState('');const [result,setResult] = useState<Result | null>(null);
  const [busy,setBusy] = useState(false);const [error,setError] = useState('');
  async function evaluate() {
    setError('');setResult(null);
    const parsed = { heat:Number(weights.heat),exposure:Number(weights.exposure),feasibility:Number(weights.feasibility) };
    if (Object.values(weights).some(v => !v.trim()) || Object.values(parsed).some(v => !Number.isFinite(v) || v<0 || v>1) || Math.abs(parsed.heat+parsed.exposure+parsed.feasibility-1)>1e-9) { setError('Enter three nonnegative weights summing to 1.');return; }
    setBusy(true);
    try {
      const ids = [versionId,...additional.split(',').map(v=>v.trim()).filter(Boolean)];
      const r = await api.POST('/priorities/evaluate',{ body:{ projectId,scenarioVersionIds:ids,weights:parsed,purpose:'RESEARCH' } });
      if (!r.data) throw new Error(r.error?.detail ?? 'Priority screening unavailable. Retry.');
      setResult({ ...r.data,evidence:r.data });
    } catch(e) { setError(e instanceof Error?e.message:'Priority screening unavailable. Retry.'); }
    finally { setBusy(false); }
  }
  return <section className="heat-layers" aria-label="Investment priority screening">
    <h4>Where should we invest first?</h4><p>EXPLORATORY policy screening · All three metrics are mandatory. Missing evidence leaves a proposal unranked.</p>
    <p>Current saved proposal version: {versionId}</p>
    <fieldset disabled={busy}><legend>Priority policy weights</legend>
      {(['heat','exposure','feasibility'] as const).map(key=><label key={key}>{key[0].toUpperCase()+key.slice(1)} weight<input type="number" step="0.01" min="0" max="1" value={weights[key]} onChange={e=>{setWeights(w=>({...w,[key]:e.target.value}));setResult(null);}} /></label>)}
      <label>Additional saved proposal version IDs, comma separated<input value={additional} onChange={e=>{setAdditional(e.target.value);setResult(null);}} /></label>
      <button onClick={()=>void evaluate()}>Evaluate priority screening</button>
    </fieldset>
    {busy && <p role="status">Evaluating scoped proposals…</p>}{error && <p role="alert">{error}</p>}
    {result && <>
      <table><caption>Policy priority results; unranked is not zero priority</caption><thead><tr><th scope="col">Proposal</th><th scope="col">Status</th><th scope="col">Score / rank</th></tr></thead><tbody>
        {result.candidates.map(c=><tr key={c.id}><th scope="row">{c.id}</th><td>{c.status}<ul>{c.missingInputs.map(reason=><li key={reason}>{reason}</li>)}</ul></td><td>{c.score===null?'Unavailable':`${c.score.toFixed(3)} / ${c.rank}`}</td></tr>)}
      </tbody></table>
      <details><summary>Weight sensitivity and fixed bounds</summary><p>All normalized bounds are fixed at 0–1. The three alternatives emphasize heat, exposure and feasibility separately; missing mandatory inputs remain unranked under each.</p>
        <pre tabIndex={0}>{JSON.stringify({ definitions:result.metricDefinitions,alternatives:result.sensitivity },null,2)}</pre></details>
      <ul>{result.limitations.map(l=><li key={l}>{l}</li>)}</ul>
      <FindingEvidence label="investment priority screening" sourceEvidence={result.evidence} product={result.product} />
    </>}
  </section>;
}
