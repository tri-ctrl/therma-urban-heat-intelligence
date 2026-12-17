import { useEffect, useMemo, useState } from 'react';
import type { Map as LibreMap } from 'maplibre-gl';
import { WorkspaceMap } from './WorkspaceMap';
import { useStudy } from './StudyContext';
import type { components } from './api/generated';
const noop = () => {}; const vertices: [number, number][] = [];
export function GisComparison({ primary, aoi, type, onClose }: { primary: LibreMap | null; aoi: components['schemas']['AoiVersion']; type: 'swipe' | 'side'; onClose: () => void }) {
  const study = useStudy(); const dates = study.snapshot?.thermal ?? [];
  const [source, setSource] = useState(() => dates.find(d => d.runId !== study.selection.thermal)?.runId ?? '');
  const [secondary, setSecondary] = useState<LibreMap | null>(null); const [swipe, setSwipe] = useState(50); const [opacity, setOpacity] = useState(.85);
  const selected = dates.find(d => d.runId === source);
  const aois = useMemo(() => [aoi], [aoi]);
  const heat = useMemo(() => selected ? { ...selected, projectId: study.projectId, raster: true, vector: false } : null, [selected, study.projectId]);
  useEffect(() => {
    if (!primary || !secondary) return;
    let syncing = false;
    const sync = (from: LibreMap, to: LibreMap) => {
      const a = from.getCenter(), b = to.getCenter();
      if (syncing || (Math.abs(a.lng - b.lng) < 1e-8 && Math.abs(a.lat - b.lat) < 1e-8 && Math.abs(from.getZoom() - to.getZoom()) < 1e-8 && Math.abs(from.getBearing() - to.getBearing()) < 1e-8 && Math.abs(from.getPitch() - to.getPitch()) < 1e-8)) return;
      syncing = true; to.jumpTo({ center: a, zoom: from.getZoom(), bearing: from.getBearing(), pitch: from.getPitch() }); syncing = false;
    };
    const forward = () => sync(primary, secondary); const backward = () => sync(secondary, primary);
    forward(); primary.on('move', forward); secondary.on('move', backward);
    return () => { primary.off('move', forward); secondary.off('move', backward); };
  }, [primary, secondary]);
  useEffect(() => { if (secondary?.getLayer('lst-raster')) secondary.setPaintProperty('lst-raster', 'raster-opacity', opacity); }, [secondary, opacity, selected]);
  return <div className={`gis-comparison gis-comparison-${type}`}>
    <div className="gis-comparison-map" style={type === 'swipe' ? { clipPath: `inset(0 0 0 ${swipe}%)` } : {}}><WorkspaceMap aois={aois} selected={aoi.aoiId} onSelect={noop} drawing={false} vertices={vertices} onVertex={noop} heatLayer={heat} onReady={setSecondary} /></div>
    <div className="gis-compare-controls">
      <label>Comparison thermal observation<select value={source} onChange={e => setSource(e.target.value)}><option value="">No comparison source</option>{dates.map(d => <option key={d.runId} value={d.runId}>{d.summary.sourceAcquiredAt}</option>)}</select></label>
      <p>Visual comparison · {selected?.summary.sourceAcquiredAt.slice(0, 10) ?? 'Unavailable'} · fixed20–65°C. Comparability DRAFT; no validated change or intervention effect.</p>
      <label>Comparison layer opacity<input type="range" min="0" max="1" step=".05" value={opacity} onChange={e => setOpacity(Number(e.target.value))} /></label>
      {type === 'swipe' && <label>Swipe divider<input type="range" min="5" max="95" value={swipe} onChange={e => setSwipe(Number(e.target.value))} /></label>}
      <button onClick={onClose}>Close comparison</button>
    </div>
  </div>;
}
