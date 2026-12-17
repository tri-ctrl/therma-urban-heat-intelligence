import { useEffect, useMemo, useRef, useState } from 'react';
import type { Map as LibreMap } from 'maplibre-gl';
import { createThermaClient } from './api/client';
import { accessToken } from './identity';
import { useStudy } from './StudyContext';
import type { FeatureChoice, LayerSetting } from './gis';
import type { components } from './api/generated';
type Envelope = components['schemas']['GisExport'];
function download(blob: Blob, name: string) { const url = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = url; a.download = name; a.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000); }
export async function verifyResearchExport(value: Envelope) {
  const bytes = new TextEncoder().encode(value.contentJson); const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(n => n.toString(16).padStart(2, '0')).join('');
  if (bytes.length !== value.contentBytes || hash !== value.contentSha256 || value.exportClass !== 'RESEARCH_ONLY') throw new Error('Research evidence integrity check failed.');
  const data = JSON.parse(value.contentJson); if (data.exportClass !== 'RESEARCH_ONLY') throw new Error('Research classification unavailable.'); return data as Record<string, unknown>;
}
async function snapshot(map: LibreMap, lines: string[], signal: AbortSignal, palette: string[]) {
  return new Promise<Blob>((resolve, reject) => {
    const timer = window.setTimeout(() => { map.off('render', render); reject(new Error('Map snapshot unavailable; wait for visible tiles and retry.')); }, 5000);
    const abort = () => { clearTimeout(timer); map.off('render', render); reject(new DOMException('Obsolete export', 'AbortError')); };
    signal.addEventListener('abort', abort, { once: true });
    function render() {
      clearTimeout(timer); signal.removeEventListener('abort', abort);
      try {
        const source = map.getCanvas(); if (source.width * source.height > 16000000) throw new Error('Map capture exceeds16million pixels; use a smaller viewport.'); const canvas = document.createElement('canvas'); canvas.width = source.width;
        const ctx = canvas.getContext('2d')!; ctx.font = '12px sans-serif'; const wrapped: string[] = [];
        for (const line of lines) { let current = ''; for (const word of line.split(' ')) { if (ctx.measureText(`${current} ${word}`).width > canvas.width - 32 && current) { wrapped.push(current); current = ''; } current += `${current ? ' ' : ''}${word}`; } wrapped.push(current); }
        canvas.height = source.height + wrapped.length * 18 + 60;
        ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, canvas.width, canvas.height); ctx.drawImage(source, 0, 0);
        ctx.font = '12px sans-serif'; ctx.fillStyle = '#243b32'; wrapped.forEach((line, i) => ctx.fillText(line, 16, source.height + 24 + i * 18));
        if (palette.length > 1) { const gradient = ctx.createLinearGradient(16, 0, 200, 0); palette.forEach((color, i) => gradient.addColorStop(i / (palette.length - 1), color)); ctx.fillStyle = gradient; ctx.fillRect(16, canvas.height - 25, Math.min(184, canvas.width - 32), 8); }
        canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('Map image unavailable.')), 'image/png');
      } catch { reject(new Error('Map capture denied or unavailable; external tile rights/CORS must permit capture.')); }
    }
    map.once('render', render); map.triggerRepaint();
  });
}
export function ResearchExports({ map, basemap, layers, feature, populationRunId, comparisonRestricted = false }: { comparisonRestricted?: boolean; populationRunId?: string; map: LibreMap | null; basemap: string; layers: LayerSetting[]; feature: FeatureChoice | null }) {
  const study = useStudy(); const s = study.selection; const api = useMemo(() => createThermaClient(accessToken), []);
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [target, setTarget] = useState<'feature' | 'proposal'>('feature');
  const [print, setPrint] = useState<{ image: string; data: Record<string, unknown> } | null>(null); const operation = useRef<AbortController | null>(null);
  const printDialog = useRef<HTMLDialogElement>(null);
  const printTrigger = useRef<HTMLButtonElement>(null);
  const closePrint = () => {
    printDialog.current?.close(); setPrint(null);
    printTrigger.current?.focus({ preventScroll: true });
  };
  const key = JSON.stringify([comparisonRestricted, populationRunId, study.projectId, study.aoiVersionId, s, basemap, feature, study.canvas?.dirty ?? study.proposalDraft?.dirty ?? false, layers.map(({ id, visible, opacity, legend }) => ({ id, visible, opacity, legend }))]);
  useEffect(() => { setBusy(false); setError(''); setPrint(null); return () => operation.current?.abort(); }, [key]);
  useEffect(() => () => { if (print) URL.revokeObjectURL(print.image); }, [print]);
  useEffect(() => {
    const dialog = printDialog.current;
    if (print && dialog && !dialog.open) {
      dialog.showModal(); dialog.scrollTop = 0;
      dialog.querySelector<HTMLElement>('h3')?.focus({ preventScroll: true });
    }
  }, [print]);
  async function run(format: 'evidence' | 'geometry' | 'snapshot' | 'print') {
    operation.current?.abort(); const controller = new AbortController(); operation.current = controller; setBusy(true); setError('');
    try {
      if (comparisonRestricted && (format === 'snapshot' || format === 'print')) throw new Error('This analytical view is restricted to local visualization; generated exports are disabled.');
      if ((format === 'snapshot' || format === 'print') && layers.some(l => l.visible && l.id.startsWith('population-'))) throw new Error('Population map export disabled pending product-specific licence applicability. Disable population layers to export other authorized research views.');
      if (study.canvas?.dirty || study.proposalDraft?.dirty) throw new Error('Save or close the unsaved proposal before exporting an immutable research view.');
      const geometry = format === 'geometry';
      const useProposal = geometry ? target === 'proposal' : !!s.proposal;
      const request: components['schemas']['GisExportRequest'] = { projectId: study.projectId, aoiVersionId: study.aoiVersionId, thermalRunId: s.thermal || null, opticalRunId: s.optical || null, hotspotRunId: s.hotspot || null, catalogueRunId: s.catalogue || null,
        populationRunId: (format === 'snapshot' || format === 'print') && !layers.some(l => l.visible && l.id.startsWith('population-')) ? null : populationRunId || null, proposalVersionId: useProposal ? s.proposal || null : null, componentId: s.component || null, feature: geometry && useProposal ? null : feature, basemapId: basemap, includeGeometry: geometry, purpose: 'RESEARCH_EXPORT' };
      const r = await api.POST('/gis/exports', { signal: controller.signal, body: request }); if (!r.data) throw new Error(r.error?.detail ?? 'Research export denied or unavailable.');
      const data = await verifyResearchExport(r.data); if (controller.signal.aborted) return;
      if (format === 'evidence') download(new Blob([JSON.stringify({ evidence: r.data, display: { camera: map ? { center: map.getCenter().toArray(), zoom: map.getZoom(), bearing: map.getBearing(), pitch: map.getPitch() } : null, layers: layers.map(({ id, visible, opacity, legend }) => ({ id, visible, opacity, legend })) } }, null, 2)], { type: 'application/json' }), 'therma-gis-research-evidence.json');
      else if (format === 'geometry') {
        if (!data.geometry) throw new Error(String(data.geometryNullReason ?? 'Permitted selected geometry unavailable.'));
        download(new Blob([JSON.stringify({ type: 'Feature', geometry: data.geometry, properties: { exportClass: 'RESEARCH_ONLY', projectId: study.projectId, aoiVersionId: study.aoiVersionId, attribution: data.attribution, sourceIdentity: data.sourceIdentity, sourceLineage: data.sourceLineage, product: data.product, comparabilityStatus: data.comparabilityStatus, independentValidation: data.independentValidation, legends: layers.filter(l => l.visible).map(l => ({ layerId: l.id, legend: l.legend })), contentSha256: r.data.contentSha256, limitations: data.limitations } }, null, 2)], { type: 'application/geo+json' }), 'therma-gis-selected-geometry.geojson');
      } else {
        if (data.mapSnapshotAllowed !== true) throw new Error('Selected source has no confirmed snapshot redistribution rights. Choose the local background or obtain authorized configuration.');
        if (!map || !map.areTilesLoaded() || map.getContainer().dataset.mapReady !== 'true') throw new Error('Wait for primary map tiles or resolve the visible tile error, then retry export.');
        const thermal = study.snapshot?.thermal.find(t => t.runId === s.thermal); const optical = study.snapshot?.vegetation.find(t => t.runId === s.optical);
        const visible = layers.filter(l => l.visible && (l.id.startsWith('lst') ? !!s.thermal : l.id.startsWith('vegetation') || l.id === 'cover' ? !!s.optical : l.id === 'context' ? !!s.component : l.id === 'proposal' ? !!s.proposal : l.id === 'hotspot' || l.id === 'persistence' ? !!s.hotspot : l.id === 'urban' ? !!s.catalogue : true));
        const lines = ['THERMA 3.0 · LOCAL RESEARCH ONLY · primary map', `Project ${study.projectId} · AOI version ${study.aoiVersionId}`,
          `LST ${thermal?.summary.sourceAcquiredAt ?? 'unavailable: no selected thermal publication'} · fixed20–65°C · native thermal100m`, `NDVI ${optical?.summary.sourceAcquiredAt ?? 'unavailable: no selected optical publication'} · unitless−1…1 · independent date`,
          ...visible.map(l => `Visible layer: ${l.title} · ${l.legend}`), 'Comparability DRAFT · review PENDING · independent validation NOT_PERFORMED', ...(Array.isArray(data.attribution) ? data.attribution.map(String) : []), 'LST is not air temperature or UTCI. Geometry is not shadow/cooling or validated temporal change.'];
        const palette = visible.some(l => l.id === 'lst-raster') ? ['#245a46', '#d9cf73', '#b53d2e'] : visible.some(l => l.id === 'vegetation-raster') ? ['#8a442a', '#f5f7f3', '#245a46'] : [];
        const blob = await snapshot(map, lines, controller.signal, palette); if (controller.signal.aborted) return;
        if (format === 'snapshot') download(blob, 'therma-gis-research-map.png');
        else {
          const image = await new Promise<string>((resolve, reject) => { const reader = new FileReader(); reader.onload = () => resolve(String(reader.result)); reader.onerror = () => reject(new Error('Printable image unavailable.')); reader.readAsDataURL(blob); });
          if (!controller.signal.aborted) setPrint({ image, data });
        }
      }
    } catch (e) { if (!controller.signal.aborted) setError(e instanceof Error ? e.message : 'Research export unavailable.'); }
    finally { if (!controller.signal.aborted) setBusy(false); }
  }
  return <details className="gis-exports"><summary>Research map & evidence exports</summary><p>Authorized research only. Exact dates, units, attribution and missing scientific status are retained. Snapshot uses the primary map; external publication remains unauthorized.</p>
    <fieldset disabled={busy}><div className="gis-row"><button onClick={() => void run('evidence')}>Download research evidence JSON</button><button disabled={comparisonRestricted || !map || layers.some(l => l.visible && l.id.startsWith('population-'))} onClick={() => void run('snapshot')}>Download attributed map PNG</button><button ref={printTrigger} disabled={comparisonRestricted || !map || layers.some(l => l.visible && l.id.startsWith('population-'))} onClick={() => void run('print')}>Prepare printable research view</button></div>
      <label>Geometry export target<select value={target} onChange={e => setTarget(e.target.value as typeof target)}><option value="feature">Selected published feature</option><option value="proposal">Selected saved proposal</option></select></label>
      <button disabled={target === 'proposal' ? !s.proposal : !feature} onClick={() => void run('geometry')}>Download permitted selected geometry</button></fieldset>
    {busy && <p role="status">Authorizing and preparing research export…</p>}{error && <p role="alert">{error}</p>}
    {print && <dialog ref={printDialog} className="research-print-report" aria-label="Printable research report" onCancel={event => { event.preventDefault(); closePrint(); }}><h3 tabIndex={-1}>THERMA research map</h3><p>LOCAL RESEARCH ONLY · no scientific/operational release. Use the browser print command for this prepared view.</p><img src={print.image} alt="Attributed primary research map with source dates, units, fixed legend and limitations" /><details><summary>Report evidence</summary><pre>{JSON.stringify(print.data, null, 2)}</pre></details><button onClick={closePrint}>Close printable view</button></dialog>}
  </details>;
}
