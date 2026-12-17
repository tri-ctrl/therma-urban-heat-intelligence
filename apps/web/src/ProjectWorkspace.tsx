import { StudyWorkspace } from './StudyWorkspace';
import { useEffect, useMemo, useRef, useState } from 'react';
import { createThermaClient } from './api/client';
import type { components } from './api/generated';
import { accessToken, identity, initializeIdentity, workspaceRedirect } from './identity';
import { StatusNotice } from './StatusNotice';
import { AppHeader } from './AppHeader';
import { parseGeometry } from './geometry';
import { WorkspaceMap } from './WorkspaceMap';

type Project = components['schemas']['Project'];
type Aoi = components['schemas']['AoiVersion'];
type Geometry = components['schemas']['Geometry'];
type Position = [number, number];
function normalizeAoi(value: Omit<Aoi, 'geometry'> & { geometry: unknown }): Aoi { return { ...value, geometry: parseGeometry(value.geometry) }; }
const emptyGeometry = JSON.stringify({ type: 'Polygon', coordinates: [] }, null, 2);
function result<const T>(response: { data?: T; error?: unknown }): T {
  if (response.error || response.data === undefined) {
    const error = response.error as { detail?: string; title?: string } | undefined;
    throw new Error(error?.detail ?? error?.title ?? 'The project request failed. Please retry.');
  }
  return response.data;
}
export default function ProjectWorkspace() {
  const [authenticated, setAuthenticated] = useState(false);
  const [initialized, setInitialized] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [loadingAois, setLoadingAois] = useState(false);
  const [catalogueBusy, setCatalogueBusy] = useState(false);
  const locked = busy || loadingAois || catalogueBusy;
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectCursor, setProjectCursor] = useState<string | null>(null);
  const [projectId, setProjectId] = useState('');
  const [aois, setAois] = useState<Aoi[]>([]);
  const [aoiCursor, setAoiCursor] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [projectName, setProjectName] = useState('');
  const [mode, setMode] = useState<'REAL' | 'SYNTHETIC'>('REAL');
  const [name, setName] = useState('');
  const [geometry, setGeometry] = useState(emptyGeometry);
  const [editing, setEditing] = useState<Aoi | null>(null);
  const [drawing, setDrawing] = useState(false);
  const [vertices, setVertices] = useState<Position[]>([]);
  const [longitude, setLongitude] = useState('');
  const [latitude, setLatitude] = useState('');
  const [projectQuery, setProjectQuery] = useState('');
  const [projectFilter, setProjectFilter] = useState<'ALL' | 'REAL' | 'SYNTHETIC'>('ALL');
  const [visibleProjects, setVisibleProjects] = useState(6);
  const [editorOpen, setEditorOpen] = useState(false);
  const connection = useRef<HTMLDetailsElement>(null);
  const api = useMemo(() => createThermaClient(accessToken), []);
  const project = projects.find(item => item.id === projectId);
  const aoi = aois.find(item => item.aoiId === selected);
  const filteredProjects = projects.filter(item => (projectFilter === 'ALL' || item.dataMode === projectFilter) && item.name.toLowerCase().includes(projectQuery.trim().toLowerCase()));
  const canWrite = identity.hasRealmRole('planner') || identity.hasRealmRole('analyst') || identity.hasRealmRole('admin');
  const selectedKey = () => `therma:project-selection:v1:${identity.subject}:${projectId}`;
  const act = async (work: () => Promise<void>) => {
    setBusy(true); setError(''); setNotice('');
    try { await work(); } catch (error) { setError(error instanceof Error ? error.message : 'Request failed. Please retry.'); }
    finally { setBusy(false); }
  };
  const loadProjects = async (cursor?: string) => {
    const data = result(await api.GET('/projects', { params: { query: { limit: 100, cursor } } }));
    let preferred = projectId;
    if (!cursor && !preferred) { try { preferred = sessionStorage.getItem(`therma:project:v1:${identity.subject}`) ?? ''; } catch { /* Use the first available project. */ } }
    if (!cursor && preferred && !data.items.some(item => item.id === preferred)) {
      const saved = await api.GET('/projects/{projectId}', { params: { path: { projectId: preferred } } });
      if (saved.data) data.items.push(saved.data);
    }
    setProjects(current => cursor ? [...current, ...data.items.filter(item => !current.some(existing => existing.id === item.id))] : data.items);
    setProjectCursor(data.nextCursor);
    if (!cursor) setProjectId(data.items.some(item => item.id === preferred) ? preferred : data.items[0]?.id ?? '');
  };
  const loadAois = async (id: string, cursor?: string) => {
    const data = result(await api.GET('/projects/{projectId}/aois', { params: { path: { projectId: id }, query: { limit: 100, cursor } } }));
    setAois(current => cursor ? [...current, ...data.items.map(normalizeAoi)] : data.items.map(normalizeAoi)); setAoiCursor(data.nextCursor);
    return data.items;
  };
  useEffect(() => {
    let active = true;
    initializeIdentity().then(async loggedIn => {
      if (!active) return;
      setAuthenticated(loggedIn);
      if (loggedIn) await act(() => loadProjects());
      if (active) setInitialized(true);
    }).catch(() => { if (active) { setInitialized(true); setError('Sign-in is unavailable. Check the local identity service and retry.'); } });
    return () => { active = false; };
  }, []);
  useEffect(() => {
    setAois([]); setSelected(null); setEditing(null); setName(''); setGeometry(emptyGeometry); setVertices([]); setDrawing(false); setAoiCursor(null); setEditorOpen(false);
    if (!projectId) { setLoadingAois(false); return; }
    try { sessionStorage.setItem(`therma:project:v1:${identity.subject}`, projectId); } catch { /* Use in-memory selection. */ }
    let active = true; const controller = new AbortController();
    setLoadingAois(true); setError('');
    api.GET('/projects/{projectId}/aois', { signal: controller.signal, params: { path: { projectId }, query: { limit: 100 } } }).then(response => {
      if (!active) return;
      const data = result(response); setAois(data.items.map(normalizeAoi)); setAoiCursor(data.nextCursor);
      let saved: string | null = null;
      try { saved = sessionStorage.getItem(selectedKey()); } catch { /* Selection still persists during this visit. */ }
      setSelected(data.items.find(item => item.aoiId === saved)?.aoiId ?? null);
    }).catch(error => { if (active) setError(error.message); }).finally(() => { if (active) setLoadingAois(false); });
    return () => { active = false; controller.abort(); };
  }, [projectId]);
  const choose = (id: string | null) => {
    setSelected(id);
    try { if (id) sessionStorage.setItem(selectedKey(), id); else sessionStorage.removeItem(selectedKey()); } catch { /* In-memory state remains available. */ }
  };
  const addVertex = (point: Position) => {
    if (!point.every(Number.isFinite) || Math.abs(point[0]) > 180 || Math.abs(point[1]) > 90) { setError('Use longitude −180 to 180 and latitude −90 to 90.'); return; }
    setVertices(current => [...current, point]); setError('');
  };
  const saveAoi = () => act(async () => {
    let parsed: Geometry;
    try { parsed = parseGeometry(JSON.parse(geometry)); } catch { throw new Error('Geometry must be valid GeoJSON.'); }
    const saved = result(await api.POST('/projects/{projectId}/aois', { params: { path: { projectId } },
      body: { name, geometry: parsed, ...(editing ? { predecessorVersionId: editing.id } : {}) } }));
    await loadAois(projectId); choose(saved.aoiId); setEditing(normalizeAoi(saved)); setNotice(`Saved ${saved.name}, version ${saved.version}.`);
  });
  const signIn = () => act(async () => { await identity.login({ redirectUri: workspaceRedirect() }); });
  return <>
    <a className="skip-link" href="#main">Skip to study workspace</a>
    <AppHeader classification={project ? `${project.dataMode} PROJECT · ${project.dataMode === 'SYNTHETIC' ? 'NOT REAL OBSERVATIONS' : 'RESEARCH ONLY'}` : 'PROJECT WORKSPACE'}>
      {authenticated && <button onClick={() => { identity.clearToken(); setAuthenticated(false); setProjects([]); setProjectId(''); void identity.logout({ redirectUri: workspaceRedirect() }); }}>Sign out</button>}
    </AppHeader>
    <main id="main" className={`project-workspace-main ${project && aoi ? 'has-study' : !authenticated ? 'auth-entry' : ''}`} tabIndex={-1}>
      <h1 className="visually-hidden">Project workspace</h1>
      {!initialized && <StatusNotice kind="loading" title="Checking sign-in">Connecting to the local identity service.</StatusNotice>}
      {error && <StatusNotice kind="error" title="Workspace request failed">{error}</StatusNotice>}
      {notice && <p role="status">{notice}</p>}
      {initialized && !authenticated && <section className="card"><p className="eyebrow">URBAN PLANNING STUDIO</p><h2>Sign in to your projects</h2><p>Explore your studies and plan with traceable research evidence.</p><button className="primary" disabled={locked} onClick={signIn}>Sign in</button><button className="text-button" onClick={() => window.location.reload()}>Retry connection</button><p className="auth-limitations">Local research workspace · scientific review pending.<br />Synthetic demonstrations are labelled separately.</p></section>}
      {initialized && authenticated && <>
        <details ref={connection} className="project-connection" open={!aoi}><summary>Study connection · {project?.name ?? 'Choose a project'} · {aoi?.name ?? 'Select an AOI'}</summary>
        <div className="project-manager">
          <nav className="project-manager-nav" aria-label="Project navigation"><span aria-current="page">Projects</span><button disabled={!aoi} onClick={() => { if (connection.current) connection.current.open = false; }}>Planning Studio <span aria-hidden="true">↗</span></button></nav>
          <header className="project-manager-heading"><div><p className="eyebrow">URBAN PLANNING STUDIO</p><h2>Your projects</h2><p className="muted">Choose a project and study area to explore the city in context.</p></div><div className="project-manager-account"><span>Signed in as {identity.tokenParsed?.preferred_username ?? 'project member'}</span><button disabled={locked} onClick={() => act(async () => { await loadProjects(); if (projectId) await loadAois(projectId); })}>Refresh workspace</button></div></header>
          <div className="project-manager-grid">
          <section className="card project-controls" aria-label="Projects">
          <div className="project-section-heading"><div><p className="eyebrow">YOUR WORKSPACE</p><h3>Project library</h3></div><span className="project-count">{projects.length} loaded</span></div>
          {!busy && projects.length === 0 && <StatusNotice kind="empty" title="No projects available">Create a project or ask a project administrator for access.</StatusNotice>}
          {busy && <StatusNotice kind="loading" title="Updating projects">Loading your authorized project library.</StatusNotice>}
          <label>Search loaded projects<input type="search" placeholder="Find a project by name" value={projectQuery} onChange={event => { setProjectQuery(event.target.value); setVisibleProjects(6); }} /></label>
          <div className="project-filters" role="group" aria-label="Project data filter">{(['ALL', 'REAL', 'SYNTHETIC'] as const).map(filter => <button key={filter} aria-pressed={projectFilter === filter} onClick={() => { setProjectFilter(filter); setVisibleProjects(6); }}>{filter === 'ALL' ? 'All projects' : filter === 'REAL' ? 'Real projects' : 'Synthetic projects'}</button>)}</div>
          <label>Project<select value={projectId} disabled={locked} onChange={event => setProjectId(event.target.value)}><option value="">Choose a project</option>{projects.map(item => <option key={item.id} value={item.id}>{item.name} · {item.dataMode}</option>)}</select></label>
          <div className="project-card-list" aria-label="Loaded projects">{filteredProjects.slice(0, visibleProjects).map(item => <button className="project-card" key={item.id} aria-pressed={item.id === projectId} disabled={locked} onClick={() => setProjectId(item.id)}>
            <span className="project-card-heading"><span className={`project-mode ${item.dataMode === 'SYNTHETIC' ? 'is-synthetic' : ''}`}>{item.dataMode}</span><span>{item.id === projectId ? 'Selected' : 'Select project'} <span aria-hidden="true">↗</span></span></span>
            <strong>{item.name}</strong><span className="project-card-date">Created <time dateTime={item.createdAt}>{new Date(item.createdAt).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })}</time> · UTC</span>
          </button>)}</div>
          {projects.length > 0 && filteredProjects.length === 0 && <StatusNotice kind="empty" title="No matching loaded projects">Try another name or data mode. Load more projects to search the next page.</StatusNotice>}
          <div className="project-pagination"><span>{Math.min(visibleProjects, filteredProjects.length)} of {filteredProjects.length} matching loaded projects</span>{filteredProjects.length > visibleProjects && <button onClick={() => setVisibleProjects(count => count + 6)}>Show more projects</button>}{projectCursor && <button disabled={locked} onClick={() => act(() => loadProjects(projectCursor))}>Load more projects</button>}</div>
          {canWrite && <details className="project-create"><summary>Create project</summary><form onSubmit={event => { event.preventDefault(); void act(async () => {
            const created = result(await api.POST('/projects', { body: { name: projectName, dataMode: mode } }));
            setProjects(current => [...current, created]); setProjectId(created.id); setProjectName(''); setNotice(`Created ${created.name}. Choose or create a study boundary to begin.`);
          }); }}><p className="muted">Keep real observations and synthetic research in separate projects.</p><div className="form-row"><label>Project name<input required maxLength={160} value={projectName} onChange={e => setProjectName(e.target.value)} /></label>
            <label>Project data mode<select value={mode} onChange={e => setMode(e.target.value as typeof mode)}><option value="REAL">REAL</option><option value="SYNTHETIC">SYNTHETIC</option></select></label><button className="primary" disabled={locked}>Create project</button></div></form></details>}
        </section>
            <section className="card project-studies" aria-label="Project boundaries">
              <div className="project-section-heading"><div><p className="eyebrow">SELECTED PROJECT</p><h3>Study areas</h3></div>{project && <span className={`project-mode ${project.dataMode === 'SYNTHETIC' ? 'is-synthetic' : ''}`}>{project.dataMode}</span>}</div>
              {!project && <StatusNotice kind="empty" title="Choose a project">Select a project from the library to see its study areas.</StatusNotice>}
              {project && <>
              <h2 className="project-selected-name">{project.name}</h2>
              <p className="muted">Open a study area to explore its map, layers and research evidence.</p>
              <label htmlFor="project-aoi">Selected AOI</label><select id="project-aoi" value={selected ?? ''} onChange={e => choose(e.target.value || null)}><option value="">No AOI selected</option>{aois.map(item => <option key={item.aoiId} value={item.aoiId}>{item.name} · v{item.version}</option>)}</select>
              <p className="project-study-selection" role="status">Selected AOI: {aoi ? `${aoi.name} · version ${aoi.version}` : 'None'}</p>
              {!loadingAois && <div className="project-study-list">{aois.map(item => <button className="project-study-card" key={item.id} aria-pressed={item.aoiId === selected} disabled={locked} onClick={() => choose(item.aoiId)}><strong>{item.name}</strong><span>Version {item.version} · {item.geometry.type} <span aria-hidden="true">↗</span></span></button>)}</div>}
              {!locked && aois.length === 0 && <StatusNotice kind="empty" title="No study boundaries">Create an AOI using the map or coordinate editor.</StatusNotice>}
              {loadingAois && <StatusNotice kind="loading" title="Loading study areas">Loading authorized boundaries for the selected project.</StatusNotice>}
              {aoiCursor && <button disabled={locked} onClick={() => act(async () => { await loadAois(projectId, aoiCursor); })}>Load more AOIs</button>}
              {aoi && <><p>{aoi.geometry.type} · WGS84 · {aoi.createdAt}</p><details><summary>Boundary evidence</summary><p>Project {aoi.projectId}. Immutable version {aoi.id}. User-defined geometry; scientific review pending. No measured temperature data.</p><pre tabIndex={0} aria-label="Boundary coordinates">{JSON.stringify(aoi.geometry, null, 2)}</pre></details>
                {canWrite && <div className="form-row"><button disabled={locked} onClick={() => { setEditing(aoi); setName(aoi.name); setGeometry(JSON.stringify(aoi.geometry, null, 2)); setDrawing(false); setVertices([]); setEditorOpen(true); }}>Edit selected AOI</button><button disabled={locked} onClick={() => act(async () => {
                  const response = await api.DELETE('/projects/{projectId}/aois/{aoiId}', { params: { path: { projectId, aoiId: aoi.aoiId } } });
                  if (response.error) throw new Error(response.error.detail ?? 'Archive failed.');
                  choose(null); setEditing(null); setName(''); setGeometry(emptyGeometry); await loadAois(projectId); setNotice('AOI archived. Its geometry versions are retained.');
                })}>Archive selected AOI</button></div>}
              </>}
              {canWrite && <details className="project-boundary-editor" open={editorOpen} onToggle={event => setEditorOpen(event.currentTarget.open)}><summary>Create or edit study boundary</summary>
                {editorOpen && <WorkspaceMap aois={aois} selected={selected} onSelect={choose} drawing={drawing} vertices={vertices} onVertex={addVertex} />}
                <form aria-label="AOI editor" onSubmit={event => { event.preventDefault(); void saveAoi(); }}>
                <h3>{editing ? `Edit AOI · version ${editing.version}` : 'Create AOI'}</h3>
                <button type="button" disabled={locked} onClick={() => { setEditing(null); setName(''); setGeometry(emptyGeometry); setVertices([]); setDrawing(false); }}>New AOI</button>
                <label>AOI name<input required maxLength={160} value={name} onChange={e => setName(e.target.value)} /></label>
                <div className="form-row"><button type="button" aria-pressed={drawing} onClick={() => setDrawing(current => !current)}>{drawing ? 'Stop drawing' : 'Draw polygon'}</button><button type="button" disabled={!vertices.length} onClick={() => setVertices(current => current.slice(0, -1))}>Undo vertex</button></div>
                <p>Click the map to add vertices, or enter longitude and latitude below. Close the polygon before saving.</p>
                <div className="form-row"><label>Longitude<input type="number" step="any" min="-180" max="180" value={longitude} onChange={e => setLongitude(e.target.value)} /></label><label>Latitude<input type="number" step="any" min="-90" max="90" value={latitude} onChange={e => setLatitude(e.target.value)} /></label>
                  <button type="button" disabled={!longitude || !latitude} onClick={() => addVertex([Number(longitude), Number(latitude)])}>Add vertex</button></div>
                <p role="status">Draft vertices: {vertices.length}</p>
                <button type="button" disabled={vertices.length < 3} onClick={() => { setGeometry(JSON.stringify({ type: 'Polygon', coordinates: [[...vertices, vertices[0]]] }, null, 2)); setDrawing(false); }}>Close polygon</button>
                <label>AOI geometry (GeoJSON)<textarea required rows={8} spellCheck={false} value={geometry} onChange={e => setGeometry(e.target.value)} /></label>
                <p className="muted">Polygon or MultiPolygon, longitude then latitude. Closed rings; at most 10,000 positions and 2,500 km² projected area. Edits create a new immutable version.</p>
                <button className="primary" disabled={locked || drawing}>Save AOI</button>
              </form></details>}
              <p className="project-research-note">{project.dataMode === 'SYNTHETIC' ? 'Synthetic project · not real observations.' : 'Local research only · scientific review pending.'} Study boundaries define your area of interest; they do not establish scientific validation.</p>
              </>}
            </section>
          </div>
        </div>
        </details>
        {project && aoi && <StudyWorkspace projectId={projectId} aoi={aoi} dataMode={project.dataMode} canWrite={canWrite} />}
      </>}
    </main>
  </>;
}
