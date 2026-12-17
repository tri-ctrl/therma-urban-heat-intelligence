import { useEffect, useMemo, useState } from 'react';
import { createThermaClient } from './api/client';
import type { components } from './api/generated';
import { accessToken } from './identity';
import { StatusNotice } from './StatusNotice';
import { JobsPanel } from './JobsPanel';
type Dataset = components['schemas']['Dataset'];
type Profile = components['schemas']['UploadProfile'];
const semantics: Profile['semanticType'][] = ['surface_temperature','air_temperature','humidity','wind_u','wind_v','radiation','elevation','canopy','land_cover','building_height','population_count','pedestrian_count'];
function value<T>(response: { data?: T; error?: { detail?: string; title?: string } }): T {
  if (!response.data) throw new Error(response.error?.detail ?? response.error?.title ?? 'Catalogue request failed. Please retry.');
  return response.data;
}
export function DataStudio({ projectId, dataMode, aoiVersionId, canWrite, onBusy }: { projectId: string; dataMode: string; aoiVersionId?: string; canWrite: boolean; onBusy: (busy: boolean) => void }) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [jobBusy, setJobBusy] = useState(false);
  const locked = busy || jobBusy;
  useEffect(() => { onBusy(locked); }, [locked, onBusy]);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [semanticType, setSemanticType] = useState<Profile['semanticType']>('surface_temperature');
  const [unit, setUnit] = useState('');
  const [crs, setCrs] = useState('');
  const [acquiredAt, setAcquiredAt] = useState('');
  const [scale, setScale] = useState('1');
  const [offset, setOffset] = useState('0');
  const [nodata, setNodata] = useState('');
  const [nodataReason, setNodataReason] = useState('');
  const [license, setLicense] = useState('');
  const [accessClass, setAccessClass] = useState<Profile['accessClass']>('INTERNAL');
  const [qaMapping, setQaMapping] = useState('{}');
  const [qaReason, setQaReason] = useState('');
  const [mapping, setMapping] = useState('{}');
  const load = async (after?: string) => {
    const page = value(await api.GET('/datasets', { params: { query: { projectId, limit: 100, cursor: after } } }));
    setDatasets(current => after ? [...current, ...page.items] : page.items); setCursor(page.nextCursor);
  };
  const act = async (work: () => Promise<void>) => {
    setBusy(true); setError('');
    try { await work(); } catch (error) { setError(error instanceof Error ? error.message : 'Catalogue request failed.'); }
    finally { setBusy(false); }
  };
  useEffect(() => { void act(() => load()); }, [projectId]);
  const upload = () => act(async () => {
    if (!file || file.size < 1 || file.size > 32 * 1024 * 1024) throw new Error('Select a file from 1 byte to 32 MiB.');
    let fields: Record<string, unknown>, qa: Record<string, unknown>;
    try { fields = JSON.parse(mapping); qa = JSON.parse(qaMapping); } catch { throw new Error('Field mapping and QA mapping must be JSON objects.'); }
    const profile: Profile = { semanticType, unit, crs, acquiredAt, scale: Number(scale), offset: Number(offset), nodata: nodata === '' ? null : Number(nodata), nodataReason: nodataReason || null, license, accessClass, qaMapping: qa, qaReason: qaReason || null, mapping: fields };
    setMessage('Checking file checksum and metadata…');
    const bytes = await file.arrayBuffer();
    const checksum = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(byte => byte.toString(16).padStart(2, '0')).join('');
    const initiated = value(await api.POST('/datasets/upload', { body: { projectId, filename: file.name, byteSize: file.size, sha256: checksum, profile } }));
    setMessage('Storing immutable original bytes…');
    // OpenAPI represents binary bodies as string; the serializer sends the original File bytes.
    value(await api.PUT('/datasets/{id}/content', { params: { path: { id: initiated.id } }, headers: { 'Content-Type': 'application/octet-stream' }, body: '', bodySerializer: () => file }));
    setMessage('Inspecting format, geometry and native metadata…');
    const inspected = value(await api.POST('/datasets/{id}/finalize', { params: { path: { id: initiated.id } } }));
    await load();
    setMessage(inspected.state === 'READY' ? 'Upload inspected. Scientific review remains pending.' : `Upload rejected: ${inspected.failureReason}`);
  });
  return <section className="card data-studio" aria-label="Data Studio">
    <h2>Data Studio</h2><p>Project catalogue · Original bytes retained · No scientific analysis runs during import.</p>
    {error && <StatusNotice kind="error" title="Catalogue request failed">{error}</StatusNotice>}
    {message && <p role="status" aria-busy={busy}>{message}</p>}
    <button disabled={locked} onClick={() => act(() => load())}>Refresh catalogue</button>
    {datasets.length === 0 && !busy && <StatusNotice kind="empty" title="No project datasets">Import licensed data with explicit units, mappings and source metadata.</StatusNotice>}
    <div className="catalogue-list">{datasets.map(dataset => <article className="list-item" key={dataset.id}>
      <h3>{dataset.filename}</h3><p>{dataset.dataMode} · {dataset.state} · Scientific review: {dataset.reviewStatus}</p>
      <p>{dataset.profile.semanticType} · {dataset.profile.unit} · {dataset.profile.acquiredAt}</p>
      {dataset.failureReason && <p>{dataset.failureReason}</p>}
      {dataset.state === 'STORED' && canWrite && <button disabled={locked} onClick={() => act(async () => { value(await api.POST('/datasets/{id}/finalize', { params: { path: { id: dataset.id } } })); await load(); })}>Inspect stored upload</button>}
      <details><summary>Dataset evidence and mapping</summary><p>SHA-256 {dataset.sha256}<br />{dataset.byteSize} bytes · {dataset.profile.accessClass}<br />Licence: {dataset.profile.license}</p><pre tabIndex={0} aria-label="Dataset metadata">{JSON.stringify({ profile: dataset.profile, inspection: dataset.inspection }, null, 2)}</pre></details>
    </article>)}</div>
    {cursor && <button disabled={locked} onClick={() => act(() => load(cursor))}>Load more datasets</button>}
    <JobsPanel key={projectId} projectId={projectId} dataMode={dataMode} aoiVersionId={aoiVersionId} datasets={datasets} canWrite={canWrite} disabled={busy} onBusy={setJobBusy} />
    {canWrite && <details><summary>Import a dataset</summary><form aria-label="Dataset upload" onSubmit={event => { event.preventDefault(); void upload(); }}>
      <label>Source file<input type="file" required accept=".tif,.tiff,.geojson,.json,.gpkg,.zip,.csv" onChange={event => setFile(event.target.files?.[0] ?? null)} /></label>
      <p>GeoTIFF/COG, GeoJSON, GeoPackage, zipped shapefile or CSV. Maximum 32 MiB. Archives must contain one flat shapefile with SHP, SHX, DBF and PRJ.</p>
      <div className="form-row"><label>Semantic type<select value={semanticType} onChange={e => setSemanticType(e.target.value as Profile['semanticType'])}>{semantics.map(type => <option key={type} value={type}>{type}</option>)}</select></label><label>Units<input required maxLength={40} placeholder="e.g. K, °C, m, class" value={unit} onChange={e => setUnit(e.target.value)} /></label></div>
      <div className="form-row"><label>Source CRS<input required maxLength={200} placeholder="e.g. EPSG:4326" value={crs} onChange={e => setCrs(e.target.value)} /></label><label>Acquisition timestamp<input required placeholder="2026-07-01T08:00:00Z" value={acquiredAt} onChange={e => setAcquiredAt(e.target.value)} /></label></div>
      <div className="form-row"><label>Scale<input type="number" step="any" required value={scale} onChange={e => setScale(e.target.value)} /></label><label>Offset<input type="number" step="any" required value={offset} onChange={e => setOffset(e.target.value)} /></label><label>Nodata value<input type="number" step="any" value={nodata} onChange={e => setNodata(e.target.value)} /></label></div>
      <label>Reason for absent nodata<input required={!nodata} value={nodataReason} onChange={e => setNodataReason(e.target.value)} /></label>
      <label>Field or band mapping (JSON)<textarea required rows={4} value={mapping} onChange={e => setMapping(e.target.value)} /></label><p>Raster: {'{"band":1}'}. Vector: {'{"valueField":"height","layer":"optional layer"}'}. CSV: {'{"valueColumn":"value","timestampColumn":"time","longitudeColumn":"lon","latitudeColumn":"lat"}'} or use stationIdColumn.</p>
      <label>QA mapping (JSON)<textarea required rows={3} value={qaMapping} onChange={e => setQaMapping(e.target.value)} /></label><label>Reason for absent QA<input value={qaReason} onChange={e => setQaReason(e.target.value)} /></label>
      <label>Dataset licence<input required maxLength={2000} value={license} onChange={e => setLicense(e.target.value)} /></label><label>Access classification<select value={accessClass} onChange={e => setAccessClass(e.target.value as Profile['accessClass'])}><option>PUBLIC</option><option>INTERNAL</option><option>RESTRICTED</option></select></label>
      <button className="primary" disabled={locked}>Upload and inspect</button>
    </form></details>}
  </section>;
}
