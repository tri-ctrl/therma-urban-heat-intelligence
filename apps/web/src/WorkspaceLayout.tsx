import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { questions, views } from './data';
import { readPreferences, writePreferences } from './mapPreferences';
import { StudyPanelResize } from './StudyPanelResize';

/** Display preferences only; the caller supplies a REAL-scoped or SYNTHETIC key. */
export function useWorkspacePanels(key: string) {
  const root = useRef<HTMLDivElement>(null);
  const saved = useMemo(() => readPreferences(key), [key]);
  const [compact, setCompact] = useState(() => window.matchMedia('(max-width: 1100px)').matches);
  const [left, setLeft] = useState(!compact && (saved.left ?? true));
  const [right, setRight] = useState(!compact && (saved.right ?? true));
  const [leftWidth, setLeftWidth] = useState(saved.leftWidth ?? 284);
  const [rightWidth, setRightWidth] = useState(Math.min(saved.rightWidth ?? 326, 430));
  useEffect(() => {
    const media = window.matchMedia('(max-width: 1100px)');
    const change = () => {
      const current = readPreferences(key);
      setCompact(media.matches); setLeft(!media.matches && (current.left ?? true)); setRight(!media.matches && (current.right ?? true));
    };
    media.addEventListener('change', change); return () => media.removeEventListener('change', change);
  }, [key]);
  useEffect(() => { writePreferences(key, { ...(!compact ? { left, right } : {}), leftWidth, rightWidth }); }, [key, compact, left, right, leftWidth, rightWidth]);
  function openLayers() { setLeft(true); if (compact) setRight(false); }
  function openInspector() { setRight(true); if (compact) setLeft(false); }
  function closePanel(side: 'layers' | 'inspector') {
    if (side === 'layers') setLeft(false); else setRight(false);
    root.current?.querySelector<HTMLButtonElement>(`.study-rail button[aria-controls="study-${side}"]`)?.focus();
  }
  return { root, compact, left, right, setLeft, setRight, leftWidth, rightWidth, setLeftWidth, setRightWidth, openLayers, openInspector, closePanel };
}

/** One Concept B shell; data access and map rendering remain in their own contexts. */
export function WorkspaceLayout({ panels, title, classification, mode, question, onMode, onQuestion, layers, inspector, map, timeline, notice, ready, mapClass = '', keepInspector = false }: {
  panels: ReturnType<typeof useWorkspacePanels>; title: ReactNode; classification: string;
  mode: typeof views[number]; question: number; onMode: (mode: typeof views[number]) => void; onQuestion: (index: number) => void;
  layers: ReactNode; inspector: ReactNode; map: ReactNode; timeline: ReactNode; notice?: ReactNode;
  ready?: boolean; mapClass?: string; keepInspector?: boolean;
}) {
  const { root, compact, left, right, setLeft, setRight, leftWidth, rightWidth, setLeftWidth, setRightWidth, openLayers, openInspector, closePanel } = panels;
  return <div className="study-workspace" ref={root} style={{ '--layers-width': `${leftWidth}px`, '--inspector-width': `${rightWidth}px` } as React.CSSProperties} data-study-ready={ready}
    onKeyDown={event => { if (compact && event.key === 'Escape' && !event.defaultPrevented && !(event.target as HTMLElement).closest('dialog')) { if (right) closePanel('inspector'); else if (left) closePanel('layers'); } }}>
    <header className="study-bar"><div><span className="eyebrow">URBAN PLANNING STUDIO</span><h2>{title}</h2></div><span className="study-classification">{classification}</span>
      <nav aria-label="Research modes">{views.map(item => <button key={item} aria-pressed={mode === item} onClick={() => { onMode(item); openInspector(); }}>{item}</button>)}</nav>
    </header>
    <nav className="study-questions" aria-label="Six intelligence questions">{questions.map(([name], index) => <button key={name} aria-pressed={question === index && mode !== 'Explore' && mode !== 'Data & Science'} onClick={() => { onQuestion(index); openInspector(); }}>{name}</button>)}</nav>
    {notice}
    <div className={`study-body ${left ? '' : 'layers-collapsed'} ${right ? '' : 'inspector-collapsed'}`}>
      <nav className="study-rail" aria-label="Workspace panels">
        <button aria-label="Layers" title="Layers and sources" aria-expanded={left} aria-controls="study-layers" onClick={() => left ? setLeft(false) : openLayers()}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5" /></svg></button>
        <button aria-label="Inspector" title="Feature inspector and accessible table" aria-expanded={right} aria-controls="study-inspector" onClick={() => right ? setRight(false) : openInspector()}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h18v16H3zM3 9h18M9 9v11M3 14h18" /></svg></button>
      </nav>
      {left && <aside id="study-layers" className="study-layers" aria-label="Layer manager"><div className="study-panel-heading"><div><span className="eyebrow">WORKSPACE TOOLS</span><h3>Layers & sources</h3></div><button aria-label="Collapse layers" onClick={() => closePanel('layers')}>×</button></div><div className="study-panel-scroll">
        <details><summary>Panel layout</summary><label>Layer panel width<input type="range" min="240" max="400" value={leftWidth} onChange={e => setLeftWidth(Number(e.target.value))} /></label><label>Inspector width<input type="range" min="300" max="430" value={rightWidth} onChange={e => setRightWidth(Number(e.target.value))} /></label></details>
        {layers}
      </div><StudyPanelResize side="layers" width={leftWidth} min={240} max={400} change={setLeftWidth} /></aside>}
      <section className={`study-map-stage ${mapClass}`} aria-label="Study map workspace">{map}</section>
      {(right || keepInspector) && <aside id="study-inspector" style={right ? undefined : { display: 'none' }} className="study-inspector" aria-label="Feature inspector"><div className="study-panel-heading"><div><span className="eyebrow">GEOGRAPHIC CONTEXT · {mode.toUpperCase()}</span><h3>{mode === 'Explore' ? 'Study overview' : 'Research inspector'}</h3></div><button aria-label="Collapse inspector" onClick={() => closePanel('inspector')}>×</button></div><div className="study-panel-scroll">{inspector}</div><StudyPanelResize side="inspector" width={rightWidth} min={300} max={430} change={setRightWidth} /></aside>}
    </div>{timeline}
  </div>;
}

export function MapToolbar({ children, fullScreen }: { children?: ReactNode; fullScreen: () => void }) {
  return <div className="study-toolbar" role="toolbar" aria-label="Map interaction tools">{children}<button onClick={fullScreen}>Full screen</button></div>;
}
