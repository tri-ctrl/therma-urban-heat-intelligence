import { useMemo,useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { FindingEvidence } from './FindingEvidence';
import type { ScreeningSelection } from './Recommendations';
type Status = Pick<components['schemas']['ValidationStatus'],'independentValidation'|'independentReference'|'unmetGates'|'requiredSources'|'limitations'|'product'|'reproducibility'> & { evidence:unknown };
export function ValidationPanel({selection}:{selection:ScreeningSelection}) {
  const api=useMemo(()=>createThermaClient(accessToken),[]);const [result,setResult]=useState<Status|null>(null);const [busy,setBusy]=useState(false);const [error,setError]=useState('');
  async function check() {setBusy(true);setError('');setResult(null);try {
    const r=await api.POST('/validation/status',{body:{selection:{...selection,bufferMeters:selection.bufferMeters as 0|100|300|500},purpose:'RESEARCH'}});
    if(!r.data)throw new Error(r.error?.detail??'Validation metadata unavailable. Retry.');setResult({...r.data,evidence:r.data});
  }catch(e){setError(e instanceof Error?e.message:'Validation metadata unavailable. Retry.');}finally{setBusy(false);}}
  return <section className="heat-layers" aria-label="Scientific validation status"><h3>Scientific validation</h3>
    <p>Software checks and independent scientific comparisons are separate. Restricted release remains unavailable.</p>
    <button disabled={busy} onClick={()=>void check()}>Check validation metadata</button>
    {busy&&<p role="status">Reading scoped source metadata…</p>}{error&&<p role="alert">{error}</p>}
    {result&&<><p role="status">Independent validation {result.independentValidation} · {result.independentReference.nullReason}</p>
      <dl><dt>Matched independent samples</dt><dd>{result.independentReference.matchedSampleSize??'Unavailable'}</dd><dt>LST bias / MAE / RMSE (K)</dt><dd>Unavailable · no suitable independent comparison</dd></dl>
      <p>{result.reproducibility.sourceCount} published source manifests available. This check does not rerun processing.</p>
      <ul>{result.unmetGates.map(gate=><li key={gate}>{gate}</li>)}</ul>
      <details><summary>Required independent references</summary><ul>{result.requiredSources.map(source=><li key={source}>{source}</li>)}</ul></details>
      <ul>{result.limitations.map(l=><li key={l}>{l}</li>)}</ul>
      <FindingEvidence label="scientific validation availability" sourceEvidence={result.evidence} product={result.product}/>
    </>}
  </section>;
}
