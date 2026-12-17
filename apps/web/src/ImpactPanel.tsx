import { useMemo,useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { FindingEvidence } from './FindingEvidence';
import type { ScreeningSelection } from './Recommendations';
type Result = Pick<components['schemas']['ImpactAvailability'],'impactDeltaK' | 'uncertainty' | 'missingInputs' | 'requiredSources' | 'product' | 'status' | 'limitations'> & { evidence: unknown };
export function ImpactPanel({selection,observations,controls}:{selection:ScreeningSelection;observations:{runId:string;date:string}[];controls:{component_id:string}[]}) {
  const api=useMemo(()=>createThermaClient(accessToken),[]);const [before,setBefore]=useState('');const [after,setAfter]=useState('');const [control,setControl]=useState('');
  const [result,setResult]=useState<Result|null>(null);const [busy,setBusy]=useState(false);const [error,setError]=useState('');
  async function evaluate() {
    setBusy(true);setError('');setResult(null);
    try {
      const r=await api.POST('/impact/evaluate',{body:{selection:{...selection,bufferMeters:selection.bufferMeters as 0|100|300|500},beforeRunId:before||null,afterRunId:after||null,controlComponentId:control||null,purpose:'RESEARCH'}});
      if(!r.data)throw new Error(r.error?.detail??'Impact input check unavailable. Retry.');setResult({...r.data,evidence:r.data});
    }catch(e){setError(e instanceof Error?e.message:'Impact input check unavailable. Retry.');}finally{setBusy(false);}
  }
  return <section className="heat-layers" aria-label="Impact assessment workflow">
    <h3>Did the intervention work?</h3><p>EXPLORATORY input workflow · No approved controls or intervention series available. Selecting dates or geometry does not approve matching.</p>
    <fieldset disabled={busy}><legend>Actual retained observations and candidate control</legend>
      <label>Before observation<select value={before} onChange={e=>{setBefore(e.target.value);setResult(null);}}><option value="">Not selected</option>{observations.map(o=><option key={o.runId} value={o.runId}>{o.date} · {o.runId.slice(0,8)}</option>)}</select></label>
      <label>After observation<select value={after} onChange={e=>{setAfter(e.target.value);setResult(null);}}><option value="">Not selected</option>{observations.map(o=><option key={o.runId} value={o.runId}>{o.date} · {o.runId.slice(0,8)}</option>)}</select></label>
      <label>Candidate control component<select value={control} onChange={e=>{setControl(e.target.value);setResult(null);}}><option value="">No candidate selected</option>{controls.filter(c=>c.component_id!==selection.componentId).map(c=><option key={c.component_id} value={c.component_id}>{c.component_id.slice(0,12)} · not reviewed</option>)}</select></label>
      <button onClick={()=>void evaluate()}>Check impact evidence</button>
    </fieldset>
    {busy&&<p role="status">Checking retained evidence…</p>}{error&&<p role="alert">{error}</p>}
    {result&&<><p role="status">Impact {result.status}: {result.impactDeltaK.nullReason}. Impact (K): unavailable.</p>
      <p>Uncertainty unavailable: {result.uncertainty.nullReason}. Independent validation NOT_PERFORMED.</p>
      <ul>{result.missingInputs.map(reason=><li key={reason}>{reason}</li>)}</ul>
      <details><summary>Required impact data sources</summary><ul>{result.requiredSources.map(source=><li key={source}>{source}</li>)}</ul></details>
      <ul>{result.limitations.map(l=><li key={l}>{l}</li>)}</ul>
      <FindingEvidence label="impact input availability" sourceEvidence={result.evidence} product={result.product} />
    </>}
  </section>;
}
