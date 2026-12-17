import { useEffect, useMemo, useState } from 'react';
import { useStudy } from './StudyContext';
import { approvedStudyWindow } from './studyMetadata';
export function GisTimeline() {
  const study = useStudy(); const { snapshot, selection, select, mode } = study;
  const dates = useMemo(() => snapshot?.thermal.slice().sort((a, b) => a.summary.sourceAcquiredAt.localeCompare(b.summary.sourceAcquiredAt)) ?? [], [snapshot]);
  const [playing, setPlaying] = useState(false); const index = dates.findIndex(d => d.runId === selection.thermal);
  useEffect(() => { setPlaying(false); }, [mode, study.error]);
  useEffect(() => {
    if (!playing || dates.length < 2) return;
    const timer = window.setInterval(() => { const next = index + 1; if (next >= dates.length) setPlaying(false); else select({ thermal: dates[next].runId }); }, 2500);
    return () => clearInterval(timer);
  }, [playing, dates, index, select]);
  return <section className="study-timeline" aria-label="Acquisition timeline"><div><strong>Thermal acquisitions</strong><small>Observed dates only · optical selection independent</small><div className="gis-row">
    <button aria-label="Previous observation" disabled={index <= 0} onClick={() => { setPlaying(false); select({ thermal: dates[index - 1].runId }); }}>‹</button>
    <button aria-pressed={playing} disabled={dates.length < 2} onClick={() => setPlaying(!playing)}>{playing ? 'Pause timeline' : 'Play timeline'}</button>
    <button aria-label="Next observation" disabled={index < 0 || index >= dates.length - 1} onClick={() => { setPlaying(false); select({ thermal: dates[index + 1].runId }); }}>›</button></div></div>
    <div className="study-dates">{dates.map((d, i) => <div key={d.runId}><button aria-pressed={selection.thermal === d.runId} onClick={() => { setPlaying(false); select({ thermal: d.runId }); }}>{d.summary.sourceAcquiredAt.slice(0, 10)}<small>{(d.summary.acceptedGridAreaFraction * 100).toFixed(0)}% support · Landsat</small></button>{i > 0 && <small>{Math.round((Date.parse(d.summary.sourceAcquiredAt) - Date.parse(dates[i - 1].summary.sourceAcquiredAt)) / 86400000)} day acquisition gap</small>}</div>)}</div>
    <details><summary>Window, acquisition & review status</summary><p>{approvedStudyWindow(snapshot)} Candidate discovery inventory is not loaded in this publication snapshot; inspect the retained acquisition evidence separately. Published display dates: {dates.length}; scientifically accepted count unavailable: {snapshot?.acceptedCountNullReason}. Comparability DRAFT; validation NOT_PERFORMED.</p><p>Acquired provider item inventory: {JSON.stringify(snapshot?.acquisitions)}. Only existing published dates play; gaps are not interpolated.</p></details>
  </section>;
}
