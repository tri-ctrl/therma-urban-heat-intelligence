import { lazy, Suspense, useEffect, useState } from 'react';
import { areas, layers, questions, readWorkspace, storageKey, type Area, type WorkspaceState } from './data';
import { EvidenceDialog } from './EvidenceDialog';
import { SchematicMap } from './SchematicMap';
import { StatusNotice } from './StatusNotice';
import { AppHeader } from './AppHeader';
import { WorkspaceLayout, MapToolbar, useWorkspacePanels } from './WorkspaceLayout';

const ProjectWorkspace = lazy(() => import('./ProjectWorkspace'));
export default function App() {
  if (new URLSearchParams(window.location.search).get('demo') === 'synthetic') return <SyntheticApp />;
  return <Suspense fallback={<><AppHeader /><main className="auth-entry"><StatusNotice kind="loading" title="Loading project workspace">Preparing Urban Planning Studio…</StatusNotice></main></>}><ProjectWorkspace /></Suspense>;
}
export function SyntheticApp() {
  const [state, setState] = useState(readWorkspace);
  const panels = useWorkspacePanels('therma:synthetic:panels:v1');
  const [evidence, setEvidence] = useState<string | null>(null);
  const [storageFailed, setStorageFailed] = useState(false);
  const area = areas.find(item => item.id === state.areaId)!;
  useEffect(() => {
    try { localStorage.setItem(storageKey, JSON.stringify(state)); }
    catch { setStorageFailed(true); }
  }, [state]);
  const chooseArea = (areaId: Area['id']) => { setState(current => ({ ...current, areaId })); panels.openInspector(); };
  const chooseQuestion = (question: number) => setState(current => ({ ...current, question,
    view: question < 2 ? 'Understand' : question < 4 ? 'Act' : 'Impact' }));
  const chooseView = (view: WorkspaceState['view']) => setState(current => ({ ...current, view,
    question: view === 'Act' ? 2 : view === 'Impact' ? 4 : view === 'Data & Science' ? current.question : 0 }));
  const evidenceButton = (title: string, compact = false) => <button className="text-button" onClick={() => setEvidence(title)} aria-label={`View evidence for ${title}`}>{compact ? 'Evidence' : 'Evidence & limitations'}</button>;

  return <>
    <a className="skip-link" href="#main">Skip to study workspace</a>
    <AppHeader synthetic classification="SYNTHETIC · NOT REAL OBSERVATIONS"><button aria-pressed={state.expert} onClick={() => { setState(current => ({ ...current, expert: !current.expert })); panels.openInspector(); }}>{state.expert ? 'Simple view' : 'Expert view'}</button></AppHeader>
    <main id="main" className="project-workspace-main has-study synthetic-workspace" tabIndex={-1}>
      <h1 className="visually-hidden">Synthetic Urban Planning Studio</h1>
      <WorkspaceLayout panels={panels} title={area.name} classification="SYNTHETIC DEMONSTRATION"
        mode={state.view} question={state.question} onMode={chooseView} onQuestion={chooseQuestion}
        notice={storageFailed && <StatusNotice kind="partial" title="Selection will last for this visit">Browser storage is unavailable. Your selected place still follows you across questions.</StatusNotice>}
        layers={<>
          <p className="note">Illustrative fixtures only. No authorized project data is accessed by this demonstration.</p>
          <h4>Illustrative layers</h4>
          <div className="layer-controls" role="group" aria-label="Map layers">{layers.map(layer => <button key={layer} aria-pressed={state.layer === layer} onClick={() => setState(current => ({ ...current, layer }))}>{layer}</button>)}</div>
          <p className="note">Shade is illustrative coverage, not a model output. Real basemaps, QA and dated acquisitions require an authorized study.</p>
        </>}
        map={<>
          <SchematicMap area={area} layer={state.layer} onSelect={chooseArea} />
          <MapToolbar fullScreen={() => { if (document.fullscreenElement) void document.exitFullscreen(); else void panels.root.current?.requestFullscreen(); }} />
          <div className="study-map-caption"><strong>Schematic · synthetic</strong><span>No real observations · no scientific evidence</span></div>
        </>}
        inspector={<>
          <label htmlFor="selected-area">Selected area (synthetic)<select id="selected-area" value={state.areaId} onChange={event => chooseArea(event.target.value as Area['id'])}>{areas.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>

          <p className="eyebrow">{state.view === 'Data & Science' ? 'DATA & SCIENCE' : questions[state.question][1].toUpperCase()}</p>
          <h2 id="insight-title">{state.view === 'Data & Science' ? 'Evidence catalogue' : questions[state.question][0]}</h2>
          <p className="selected-place" role="status">{area.name} · Synthetic study</p>
      <section className="synthetic-metrics" aria-label="Selected area metrics">
        {([
          ['Surface temperature', `${area.lst}°C`, 'Illustrative LST · not air temperature'],
          ['Vegetation', `${area.vegetation}%`, 'Illustrative land coverage · not canopy'],
          ['Shade', `${area.shade}%`, 'Illustrative coverage · not modelled'],
        ] as const).map(([title, value, description]) => <article className="metric-card" key={title}>
          <h3>{title}</h3><div className={`metric ${title === 'Surface temperature' ? 'thermal-value' : ''}`} data-testid={`metric-${title}`}>{value}</div><p className="muted">{description}</p>{evidenceButton(title, true)}
        </article>)}
      </section>
          {state.view === 'Data & Science' ? <>
            <StatusNotice kind="empty" title="No project datasets in this synthetic demo">Open the authenticated project workspace to inspect actual published data and availability.</StatusNotice>
            {['Landsat 8/9', 'Sentinel-2', 'OpenStreetMap', 'ERA5-Land', 'WorldPop', 'Custom data'].map(source => <div className="list-item" key={source}><strong>{source}</strong><p className="muted">Illustrative catalogue entry · actual availability is project-specific</p></div>)}
          </> : <>
            {state.question === 0 && <>
              <p>This synthetic example combines exposed surfaces, vegetation and shade. Real observations and QA are needed to assess potential associations.</p>
              {[['Impervious surface', area.impervious], ['Vegetation coverage', area.vegetation], ['Shade coverage', area.shade]].map(([title, value]) => <div className="coverage" key={title}>
                <div className="row"><span>{title}</span><strong>{value}%</strong></div><div className="bar" aria-hidden="true"><span style={{ width: `${value}%` }} /></div>
              </div>)}
              <h3>Surrounding objects</h3><ul>{area.objects.map(object => <li key={object}>{object}</li>)}</ul>
              <p className="note">Potential associations only. LST is surface skin temperature. Air temperature and UTCI are unavailable without suitable meteorological and radiation inputs.</p>
            </>}
            {state.question === 1 && <><div className="metric" data-testid="population">{area.population.toLocaleString('en-US')}</div><p>Illustrative residential population proxy</p><ul>{area.objects.map(object => <li key={object}>{object}</li>)}</ul><p className="note">Actual occupancy, time-specific exposure and individual heat risk are unknown. This is not personal health guidance.</p></>}
            {state.question === 2 && <>{area.actions.map(action => <article className="list-item" key={action}><h3>{action}</h3><p className="muted">Candidate · Feasibility pending</p></article>)}<p className="note">Water, maintenance, access and local planning constraints require review.</p><button className="primary" onClick={() => chooseQuestion(3)}>Design a scenario</button></>}
            {state.question === 3 && <StatusNotice kind="empty" title="Scenario not evaluated">Approved intervention geometry, heights, solar inputs and cost assumptions are required. No cooling benefit has been computed.</StatusNotice>}
            {state.question === 4 && <StatusNotice kind="empty" title="Candidates remain unranked">Investment ranking requires approved heat, exposure and feasibility inputs. Missing inputs are unavailable, never zero.</StatusNotice>}
            {state.question === 5 && <StatusNotice kind="empty" title="Impact not evaluated">No intervention has been measured. Comparable before/after observations and matched controls are required.</StatusNotice>}
          </>}
          {evidenceButton(state.view === 'Data & Science' ? 'Evidence catalogue' : questions[state.question][0])}
          {state.expert && <aside className="expert-details" aria-label="Scientific evidence"><h3>Scientific evidence</h3><p>Source: synthetic fixture v1<br />Acquisition: unavailable<br />Proposed grid: 100 m<br />Confidence: not assessed<br />Review: pending</p><p>No scientific algorithm has produced these values.</p></aside>}
        </>}
        timeline={<section className="study-timeline" aria-label="Acquisition timeline"><div><strong>Observation timeline</strong><small>Illustrative fixture v1</small></div><p>No real acquisitions connected. Dates and gaps require approved observations.</p></section>} />
    </main>
    <EvidenceDialog finding={evidence} onClose={() => setEvidence(null)} />
  </>;
}
