import { useEffect, useMemo, useState } from 'react';
import { createThermaClient } from './api/client';
import type { components } from './api/generated';
import { accessToken } from './identity';
import { StatusNotice } from './StatusNotice';
type Job = components['schemas']['Job'];
type AcquiredAsset = components['schemas']['AcquiredAsset'];
type Dataset = components['schemas']['Dataset'];
function value<T>(response: { data?: T; error?: { detail?: string; title?: string } }): T {
  if (!response.data) throw new Error(response.error?.detail ?? response.error?.title ?? 'Job request failed. Retry the connection.');
  return response.data;
}
export function JobsPanel({ projectId, dataMode, aoiVersionId, datasets, canWrite, disabled, onBusy }: { projectId: string; dataMode: string; aoiVersionId?: string; datasets: Dataset[]; canWrite: boolean; disabled: boolean; onBusy: (busy: boolean) => void }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [assets, setAssets] = useState<AcquiredAsset[]>([]);
  const [assetCursor, setAssetCursor] = useState<string | null>(null);
  const [cursor, setCursor] = useState<string | null>(null);
  const [datasetId, setDatasetId] = useState('');
  const [provider, setProvider] = useState<'LANDSAT' | 'SENTINEL2' | 'OSM'>('LANDSAT');
  const [startDate, setStartDate] = useState('2023-06-01');
  const [endDate, setEndDate] = useState('2026-09-30');
  const [cloud, setCloud] = useState(20);
  const [scenes, setScenes] = useState(1);
  const [thermalId, setThermalId] = useState('');
  const [opticalId, setOpticalId] = useState('');
  const [vegetationKey, setVegetationKey] = useState<string | null>(null);
  const [sourceRunId, setSourceRunId] = useState('');
  const [tileKey, setTileKey] = useState<string | null>(null);
  const [lstKey, setLSTKey] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const locked = busy || disabled;
  const [error, setError] = useState('');
  const [evidence, setEvidence] = useState('');
  const [requestKey, setRequestKey] = useState<string | null>(null);
  const [lastJobId, setLastJobId] = useState('');
  useEffect(() => { setRequestKey(null); setLSTKey(null); setVegetationKey(null); }, [aoiVersionId]);
  const active = (job: Job) => ['QUEUED', 'RUNNING', 'VALIDATING'].includes(job.state);
  const load = async (after?: string) => {
    const page = value(await api.GET('/jobs', { params: { query: { projectId, limit: 100, cursor: after } } }));
    let items = page.items;
    if (!after && lastJobId && !items.some(job => job.id === lastJobId)) items = [value(await api.GET('/jobs/{id}', { params: { path: { id: lastJobId } } })), ...items];
    setJobs(current => after ? [...current.filter(job => !items.some(item => item.id === job.id)), ...items] : items); setCursor(page.nextCursor);
  };
  useEffect(() => {
    let alive = true;
    let timer: ReturnType<typeof setTimeout>;
    const refresh = async () => {
      try {
        const page = value(await api.GET('/jobs', { params: { query: { projectId, limit: 100 } } }));
        if (lastJobId && !page.items.some(job => job.id === lastJobId)) page.items.unshift(value(await api.GET('/jobs/{id}', { params: { path: { id: lastJobId } } })));
        if (alive) { setJobs(current => [...page.items, ...current.filter(job => !page.items.some(item => item.id === job.id))]); setCursor(page.nextCursor); }
      } catch (error) { if (alive) setError(error instanceof Error ? error.message : 'Job refresh failed.'); }
      finally { if (alive) timer = setTimeout(refresh, 3000); }
    };
    void refresh();
    return () => { alive = false; clearTimeout(timer); };
  }, [projectId, lastJobId]);
  const publishedCount = jobs.filter(job => job.state === 'SUCCEEDED').length;
  const loadAssets = async (after?: string) => {
    const page = value(await api.GET('/ingestion/assets', { params: { query: { projectId, limit: 50, cursor: after } } }));
    setAssets(current => after ? [...current, ...page.items] : page.items); setAssetCursor(page.nextCursor);
  };
  useEffect(() => { if (dataMode === 'REAL') void loadAssets().catch(error => setError(error instanceof Error ? error.message : 'Public asset catalogue unavailable.')); }, [projectId, dataMode, publishedCount]);
  const act = async (work: () => Promise<void>) => {
    setBusy(true); onBusy(true); setError('');
    try { await work(); } catch (error) { setError(error instanceof Error ? error.message : 'Job request failed.'); }
    finally { setBusy(false); onBusy(false); }
  };
  return <section aria-label="Project jobs" className="jobs-panel">
    <h3>Jobs & provenance</h3><p>{dataMode === 'REAL' ? 'Public data acquisition requires an approved AOI version. Original imagery, QA and provenance are retained; scientific review stays pending.' : 'SYNTHETIC input audit verifies original bytes and records lineage. No temperature analysis or scientific validation is available.'}</p>
    {error && <StatusNotice kind="error" title="Job request failed">{error}</StatusNotice>}
    <button disabled={locked} onClick={() => act(() => load())}>Refresh jobs</button>
    {jobs.length === 0 && <p>No project jobs.</p>}
    {canWrite && dataMode === 'SYNTHETIC' && <form aria-label="Input audit" onSubmit={event => { event.preventDefault(); void act(async () => {
      if (!aoiVersionId || !datasetId) throw new Error('Select an AOI and a READY dataset.');
      const key = requestKey ?? crypto.randomUUID(); setRequestKey(key);
      const job = value(await api.POST('/analysis/runs', { params: { header: { 'Idempotency-Key': key } }, body: { projectId, aoiVersionId, algorithmId: 'INPUT_AUDIT', algorithmVersion: '1.0.0', datasetIds: [datasetId], config: {} } }));
      setLastJobId(job.id); setJobs(current => [job, ...current.filter(item => item.id !== job.id)]); setRequestKey(null);
    }); }}>
      <label>Audit input<select required value={datasetId} disabled={locked} onChange={event => { setDatasetId(event.target.value); setRequestKey(null); }}><option value="">Choose a READY dataset</option>{datasets.filter(item => item.state === 'READY').map(item => <option key={item.id} value={item.id}>{item.filename}</option>)}</select></label>
      <p>{aoiVersionId ? 'Uses the selected immutable AOI version.' : 'Select a study AOI before starting a job.'}</p>
      <button disabled={locked || !aoiVersionId || !datasetId}>Run synthetic input audit</button>
    </form>}
    {canWrite && dataMode === 'REAL' && <form aria-label="Public data acquisition" onChange={() => setRequestKey(null)} onSubmit={event => { event.preventDefault(); void act(async () => {
      if (!aoiVersionId) throw new Error('Select an approved study AOI.');
      const key = requestKey ?? crypto.randomUUID(); setRequestKey(key);
      const job = value(await api.POST('/ingestion/runs', { params: { header: { 'Idempotency-Key': key } }, body: { projectId, aoiVersionId, provider, config: { startDate, endDate, maxCloudPercent: cloud, maxScenes: scenes } } }));
      setLastJobId(job.id); setJobs(current => [job, ...current.filter(item => item.id !== job.id)]); setRequestKey(null);
    }); }}>
      <label>Public source<select disabled={locked} value={provider} onChange={e => setProvider(e.target.value as typeof provider)}><option value="LANDSAT">Landsat 8/9 L2SP</option><option value="SENTINEL2">Sentinel-2 L2A</option><option value="OSM">OpenStreetMap current snapshot</option></select></label>
      <div className="form-row"><label>Start date<input type="date" required value={startDate} disabled={locked || provider === 'OSM'} onChange={e => setStartDate(e.target.value)} /></label><label>End date<input type="date" required value={endDate} disabled={locked || provider === 'OSM'} onChange={e => setEndDate(e.target.value)} /></label></div>
      <div className="form-row"><label>Maximum scene cloud (%)<input type="number" min="0" max="100" required value={cloud} disabled={locked || provider === 'OSM'} onChange={e => setCloud(Number(e.target.value))} /></label><label>Maximum usable scenes<input type="number" min="1" max="10" required value={scenes} disabled={locked || provider === 'OSM'} onChange={e => setScenes(Number(e.target.value))} /></label></div>
      <p>June–September within the approved 2023–2026 study. Water, cloud and shadow are excluded from land coverage. OSM is a current map snapshot with unknown completeness and historical alignment.</p>
      <button disabled={locked || !aoiVersionId}>Acquire public data</button>
    </form>}
    <div className="catalogue-list">{jobs.map(job => <article key={job.id} className="list-item" aria-label={`Job ${job.id}`}>
      <p>{job.dataMode} · {job.state} · Attempt {job.attempt}/3 · Scientific review: {job.reviewStatus}</p>
      <progress max={100} value={job.progress} aria-label={`Job ${job.id} progress`} /> <span>{job.progress}%</span>
      {job.errorCode && <p>Last failure: {job.errorCode}. {job.state === 'QUEUED' ? 'Retry scheduled automatically.' : 'Inspect inputs before submitting a new job.'}</p>}
      {canWrite && active(job) && <button disabled={locked} onClick={() => act(async () => { value(await api.POST('/jobs/{id}/cancel', { params: { path: { id: job.id } } })); await load(); })}>Cancel job</button>}
      {job.state === 'SUCCEEDED' && <button disabled={locked} onClick={() => act(async () => { setEvidence(JSON.stringify(value(await api.GET('/runs/{id}/manifest', { params: { path: { id: job.runId } } })), null, 2)); })}>View run manifest</button>}
      <p>Run {job.runId}<br />Updated {job.updatedAt}</p>
    </article>)}</div>
    {cursor && <button disabled={locked} onClick={() => act(() => load(cursor))}>Load more jobs</button>}
    {canWrite && dataMode === 'REAL' && <form aria-label="Land surface temperature processing" onSubmit={event => { event.preventDefault(); void act(async () => {
      if (!aoiVersionId || !thermalId) throw new Error('Select an approved AOI and original Landsat thermal asset.');
      const key = lstKey ?? crypto.randomUUID(); setLSTKey(key);
      const job = value(await api.POST('/analysis/lst/runs', { params: { header: { 'Idempotency-Key': key } }, body: { projectId, aoiVersionId, provider: 'LANDSAT_LST', thermalAssetId: thermalId, config: {} } }));
      setLastJobId(job.id); setJobs(current => [job, ...current.filter(item => item.id !== job.id)]); setLSTKey(null);
    }); }}>
      <h3>Land surface temperature</h3><p>100 m surface skin temperature at overpass. Water, cloud and mixed AOI boundary cells are excluded. Air temperature, UTCI and scientific validation remain unavailable.</p>
      <label>Landsat thermal original<select required value={thermalId} disabled={locked} onChange={e => { setThermalId(e.target.value); setLSTKey(null); }}><option value="">Choose an acquired ST_B10 original</option>{assets.filter(asset => asset.provider === 'LANDSAT' && asset.asset_name === 'lwir11').map(asset => <option key={asset.id} value={asset.id}>{asset.item_id}</option>)}</select></label>
      <button disabled={locked || !aoiVersionId || !thermalId}>Compute LST at 100 m</button>
    </form>}
    {canWrite && dataMode === 'REAL' && <form aria-label="Vegetation processing" onSubmit={event => { event.preventDefault(); void act(async () => {
      if (!aoiVersionId || !opticalId) throw new Error('Select an approved AOI and original Sentinel red asset.');
      const key = vegetationKey ?? crypto.randomUUID(); setVegetationKey(key);
      const job = value(await api.POST('/analysis/vegetation/runs', { params: { header: { 'Idempotency-Key': key } }, body: { projectId, aoiVersionId, opticalAssetId: opticalId } }));
      setLastJobId(job.id); setJobs(current => [job, ...current.filter(item => item.id !== job.id)]); setVegetationKey(null);
    }); }}><h3>Vegetation & historical land cover</h3><p>Reuses acquired Sentinel red/NIR/SCL originals for NDVI on the approved 100 m grid. ESA WorldCover 2021 is acquired once as historical classification context; study-period paired inference is disabled. Canopy fraction remains unavailable.</p>
      <label>Sentinel red original<select required value={opticalId} disabled={locked} onChange={e => { setOpticalId(e.target.value); setVegetationKey(null); }}><option value="">Choose an acquired Sentinel original</option>{assets.filter(asset => asset.provider === 'SENTINEL2' && asset.asset_name === 'red').map(asset => <option key={asset.id} value={asset.id}>{asset.item_id}</option>)}</select></label>
      <button disabled={locked || !aoiVersionId || !opticalId}>Compute NDVI and historical land cover</button>
    </form>}
    {canWrite && dataMode === 'REAL' && <form aria-label="Prepare scientific map layers" onSubmit={event => { event.preventDefault(); void act(async () => {
      const key = tileKey ?? crypto.randomUUID(); setTileKey(key);
      const job = value(await api.POST('/analysis/tiles/runs', { params: { header: { 'Idempotency-Key': key } }, body: { projectId, sourceRunId } }));
      setLastJobId(job.id); setJobs(current => [job, ...current.filter(item => item.id !== job.id)]); setTileKey(null);
    }); }}><h3>Prepare map layers</h3><p>Creates display COGs and QA vector tiles from an existing published LST run. Original analysis pixels and source assets are preserved.</p>
      <label>Published LST run<select required value={sourceRunId} onChange={e => { setSourceRunId(e.target.value); setTileKey(null); }}><option value="">Choose a published LST run</option>{assets.filter(asset => asset.provider === 'LANDSAT_LST' && asset.asset_name === 'surface-temperature-c.tif').map(asset => <option key={asset.id} value={asset.run_id}>{asset.run_id}</option>)}</select></label>
      <button disabled={locked || !sourceRunId}>Prepare map layers</button>
    </form>}
    {dataMode === 'REAL' && <section aria-label="Acquired public assets"><h3>Acquired public assets</h3>
      {assets.length === 0 && <p>No public assets have been published in this project.</p>}
      {assets.map(asset => <article key={asset.id} className="list-item"><h4>{asset.item_id}</h4><p>{asset.provider} · {asset.asset_name} · {asset.byte_size.toLocaleString()} bytes</p><details><summary>Source, QA and checksum</summary><p>SHA-256 {asset.sha256}</p><pre tabIndex={0}>{JSON.stringify(asset.metadata, null, 2)}</pre></details></article>)}
      {assetCursor && <button disabled={locked} onClick={() => act(() => loadAssets(assetCursor))}>Load more public assets</button>}
    </section>}
    {evidence && <details open><summary>Published run evidence · {dataMode}</summary><pre tabIndex={0} aria-label="Run manifest">{evidence}</pre></details>}
  </section>;
}
