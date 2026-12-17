import { useMemo,useState } from 'react';
import type { components } from './api/generated';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { FindingEvidence } from './FindingEvidence';
import type { ScreeningSelection } from './Recommendations';
export function ReportPanel({selection}:{selection:ScreeningSelection}) {
  const api=useMemo(()=>createThermaClient(accessToken),[]);const [versions,setVersions]=useState('');const [report,setReport]=useState<components['schemas']['ResearchReport']|null>(null);const [busy,setBusy]=useState(false);const [error,setError]=useState('');
  async function exportReport(){setBusy(true);setError('');setReport(null);try {
    const r=await api.POST('/reports',{body:{selection:{...selection,bufferMeters:selection.bufferMeters as 0|100|300|500},scenarioVersionIds:versions.split(',').map(v=>v.trim()).filter(Boolean),purpose:'RESEARCH_EXPORT'}});
    if(!r.data)throw new Error(r.error?.detail??'Research export unavailable. Retry.');setReport(r.data);
    const url=URL.createObjectURL(new Blob([JSON.stringify(r.data,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download=`therma-REAL-RESEARCH-${selection.componentId.slice(0,12)}.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }catch(e){setError(e instanceof Error?e.message:'Research export unavailable. Retry.');}finally{setBusy(false);}}
  return <section className="heat-layers" aria-label="Research evidence export"><h3>Research evidence export</h3>
    <p>REAL · EXPLORATORY RESEARCH ONLY · Independent validation NOT_PERFORMED · Operational use disabled. Export contains source dates, QA, lineage, assumptions and missing-data reasons.</p>
    <label>Optional saved proposal version IDs for export<input disabled={busy} value={versions} onChange={e=>{setVersions(e.target.value);setReport(null);}} /></label>
    <button disabled={busy} onClick={()=>void exportReport()}>Download research evidence JSON</button>
    {busy&&<p role="status">Preparing scoped research export…</p>}{error&&<p role="alert">{error}</p>}
    {report&&<><p role="status">{report.label} · {report.contentBytes} bytes · SHA-256 {report.contentSha256}</p>
      <FindingEvidence label="research export" sourceEvidence={{...report,content:JSON.parse(report.contentJson)}} product={report.product}/></>}
  </section>;
}
