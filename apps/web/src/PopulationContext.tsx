import { useEffect, useMemo, useState } from 'react';
import type { Map as LibreMap } from 'maplibre-gl';
import { createThermaClient } from './api/client';
import { accessToken, identity } from './identity';
import { useStudy } from './StudyContext';
import { verifyResearchExport } from './ResearchExports';
import { StatusNotice } from './StatusNotice';
import { preferenceKey, readPreferences, writePreferences } from './mapPreferences';
import type { components } from './api/generated';
import type { FeatureChoice, LayerSetting } from './gis';
import type { MapGeometry } from './useGisMap';
export type PopulationDataset = import('openapi-typescript-helpers').Readable<components['schemas']['PopulationDataset']>;
type Result = import('openapi-typescript-helpers').Readable<components['schemas']['PopulationResult']>;
export function usePopulationInventory(projectId: string, aoiVersionId: string) {
  const api = useMemo(() => createThermaClient(accessToken), []);
  const [items, setItems] = useState<PopulationDataset[]>([]); const [error, setError] = useState(''); const [loading, setLoading] = useState(true); const [revision, setRevision] = useState(0);
  const key = preferenceKey(identity.subject, projectId, aoiVersionId);
  const [runId, setRunId] = useState(() => readPreferences(key).selection?.population ?? '');
  useEffect(() => {
    const c = new AbortController(); setLoading(true); setError(''); setItems([]);
    void api.GET('/population/datasets', { signal: c.signal, params: { query: { projectId, aoiVersionId } } }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Population inventory unavailable.');
      if (!Array.isArray(r.data.items) || r.data.items.some(i => !i.product?.referenceYear || !i.summary || !i.runId)) throw new Error('Population inventory response is unsupported.');
      if (!c.signal.aborted) { setItems(r.data.items); setRunId(current => current || r.data.items[0]?.runId || ''); }
    }).catch(e => { if (!c.signal.aborted) setError(e.message); }).finally(() => { if (!c.signal.aborted) setLoading(false); });
    return () => c.abort();
  }, [api, projectId, aoiVersionId, revision]);
  const select = (id: string) => { setRunId(id); writePreferences(key, { selection: { ...readPreferences(key).selection, population: id } }); };
  return { items, runId, select, dataset: items.find(i => i.runId === runId) ?? null, error, loading, refresh: () => setRevision(n => n + 1) };
}
const number = (value: number | null | undefined, digits = 1) => value == null ? 'Unavailable' : value.toLocaleString(undefined, { maximumFractionDigits: digits });
export function PopulationPanel({ dataset, choice, temporary, onOverlap }: { dataset: PopulationDataset | null; choice: FeatureChoice | null; temporary: MapGeometry; onOverlap: (data: GeoJSON.FeatureCollection | null) => void }) {
  const study = useStudy(); const s = study.selection; const api = useMemo(() => createThermaClient(accessToken), []);
  const [support, setSupport] = useState<'aoi' | 'polygon' | 'feature'>('aoi'); const [data, setData] = useState<Result | null>(null); const [error, setError] = useState(''); const [busy, setBusy] = useState(false); const [revision, setRevision] = useState(0);
  async function exportMetadata() {
    if (!dataset) return;
    try {
      const r = await api.GET('/population/exports/metadata', { params: { query: { projectId: study.projectId, aoiVersionId: study.aoiVersionId, runId: dataset.runId, thermalRunId: s.thermal || undefined } } });
      if (!r.data) throw new Error(r.error?.detail ?? 'Source metadata export unavailable.');
      await verifyResearchExport(r.data);
      const url = URL.createObjectURL(new Blob([JSON.stringify(r.data, null, 2)], { type: 'application/json' })); const a = document.createElement('a'); a.href = url; a.download = 'therma-population-source-metadata-only.json'; a.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { setError(e instanceof Error ? e.message : 'Source metadata export unavailable.'); }
  }
  const canPolygon = temporary?.type === 'Polygon'; const canFeature = choice?.kind === 'thermal' || choice?.kind === 'urban';
  const key = JSON.stringify([study.projectId, study.aoiVersionId, dataset?.runId, s.thermal, s.optical, s.catalogue, study.buffer, support, support === 'polygon' ? temporary : null, support === 'feature' ? choice : null, revision]);
  useEffect(() => {
    const c = new AbortController(); setData(null); setError(''); onOverlap(null); setBusy(false);
    if (!dataset) return;
    if (support === 'polygon' && !canPolygon) { setError('Draw or enter a polygon with Spatial query & metric measurement.'); return; }
    if (support === 'feature' && !canFeature) { setError('Select an existing thermal cell or mapped facility. Persistence-based exposure is restricted under the DRAFT comparability policy.'); return; }
    const body: components['schemas']['PopulationQuery'] = { projectId: study.projectId, aoiVersionId: study.aoiVersionId, populationRunId: dataset.runId, thermalRunId: s.thermal || null, opticalRunId: s.optical || null, purpose: 'RESEARCH', bufferMeters: study.buffer };
    if (support === 'polygon') body.geometry = temporary as components['schemas']['Geometry'];
    if (support === 'feature' && choice?.kind === 'thermal') { body.thermalRunId = choice.runId; body.thermalCellId = choice.id; }
    if (support === 'feature' && choice?.kind === 'urban') { body.catalogueRunId = choice.runId; body.objectId = choice.id; }
    setBusy(true);
    void api.POST('/population/summaries', { signal: c.signal, body }).then(r => {
      if (!r.data) throw new Error(r.error?.detail ?? 'Population summary unavailable. Retry.');
      if (!c.signal.aborted) {
        setData(r.data);
        const distribution = r.data.thermalOverlap?.distribution ?? [];
        const features = distribution.flatMap(item => item.geometry && typeof item.geometry === 'object' ? [{ type: 'Feature' as const, geometry: item.geometry as unknown as GeoJSON.Geometry, properties: { population: item.estimatedPopulationOnJointSupport, temperature: item.observedSurfaceTemperatureC, id: item.thermalCellId } }] : []);
        onOverlap({ type: 'FeatureCollection', features });
      }
    }).catch(e => { if (!c.signal.aborted) setError(e.message); }).finally(() => { if (!c.signal.aborted) setBusy(false); });
    return () => c.abort();
  }, [api, key, onOverlap]);
  if (!dataset) return <StatusNotice kind="empty" title="Population unavailable">Select a published local research population source. Missing population remains unavailable.</StatusNotice>;
  return <section aria-label="Population and descriptive thermal overlap" className="gis-feature population-panel"><h3>Estimated residential population</h3>
    <p>MODELLED · WorldPop {dataset.product.referenceYear} · local research only. Review PENDING · independent validation NOT_PERFORMED.</p>
    <label>Population analysis area<select value={support} onChange={e => setSupport(e.target.value as typeof support)}><option value="aoi">Existing study AOI</option><option value="polygon">Drawn analysis polygon</option><option value="feature">Selected thermal cell / mapped facility</option></select></label>
    <p>{dataset.product.nativeResolution}. Analysis: native cells allocated by equal-area intersections in EPSG:6933; uniform density within source cells.</p>
    {busy && <StatusNotice kind="loading" title="Calculating native population support">Reading the selected source and observation.</StatusNotice>}
    {error && <StatusNotice kind="error" title="Population analysis unavailable">{error}<span><button onClick={() => setRevision(n => n + 1)}>Retry population analysis</button></span></StatusNotice>}
    {data && <>
      <dl><dt>Estimated persons on valid support</dt><dd>{number(data.estimatedPopulationOnValidSupport)}</dd><dt>Whole selection population</dt><dd>{data.residentialPopulationProxy == null ? `Unavailable · ${data.nullReason}` : number(data.residentialPopulationProxy)}</dd>
        <dt>Valid population coverage</dt><dd>{number(data.validCoverageFraction * 100, 2)}% · {number(data.validAreaM2, 0)} m²</dd><dt>NoData area</dt><dd>{number(data.noDataAreaM2, 0)} m² · unknown population</dd>
        <dt>Authorized AOI support</dt><dd>{number((data.aoiCoverageFraction ?? 1) * 100, 2)}% of requested area</dd><dt>Density on valid support</dt><dd>{number(data.densityPerKm2ValidSupport)} estimated persons/km²</dd>
        <dt>LST observation</dt><dd>{String(data.thermalSource?.sourceAcquiredAt ?? 'Unavailable · no single observation selected')}</dd>
        <dt>Population-weighted observed surface temperature</dt><dd>{number(data.thermalOverlap?.populationWeightedObservedSurfaceTemperatureC)}{data.thermalOverlap?.populationWeightedObservedSurfaceTemperatureC == null ? '' : ' °C'}</dd>
        <dt>Joint valid analytical coverage</dt><dd>{data.thermalOverlap ? `${number(data.thermalOverlap.jointCoverageFraction * 100, 2)}% · ${number(data.thermalOverlap.populationOnJointSupport)} estimated persons` : 'Unavailable · select an individual LST observation'}</dd>
      </dl>
      <StatusNotice kind="partial" title="Different source dates">WorldPop 2020 and the selected later LST observation have different reference dates. This is descriptive spatial overlap. LST is surface temperature; residential estimates are not people present at overpass, personal exposure, air-temperature exposure or health risk.</StatusNotice>
      {data.facility && <><h4>Selected mapped facility context</h4><p>Source {String(data.facility.source_id)} · {study.buffer} m requested context. Attributes and surrounding support come from retained inventory; occupancy and medical vulnerability are unknown.</p><p>Observed NDVI: {data.vegetationContext?.mean_ndvi == null ? 'Unavailable' : String(data.vegetationContext.mean_ndvi)} · independent optical date; valid area {data.vegetationContext?.valid_area_m2 == null ? 'Unavailable' : String(data.vegetationContext.valid_area_m2)} m².</p></>}
      <details><summary>Population source, coverage & allocation evidence</summary><pre tabIndex={0}>{JSON.stringify(data, null, 2)}</pre></details>
    </>}
    <p>{dataset.product.attribution}</p><p><a href={dataset.product.sourceUrl} target="_blank" rel="noreferrer">WorldPop product and licence terms</a> · {dataset.product.license}</p>
    <button onClick={() => void exportMetadata()}>Download population source metadata only</button>
    <p>Population downloads, affected map exports and external distribution are disabled pending product-specific licence applicability. Missing coverage is never extrapolated.</p>
  </section>;
}
export function usePopulationMap(map: LibreMap | null, projectId: string, aoiVersionId: string, dataset: PopulationDataset | null, layers: LayerSetting[], overlap: GeoJSON.FeatureCollection | null) {
  const runId = dataset?.runId ?? '';
  useEffect(() => {
    if (!map) return;
    for (const kind of ['count', 'density']) {
      const id = `population-${kind}`;
      if (map.getLayer(id)) map.removeLayer(id); if (map.getSource(id)) map.removeSource(id);
      if (!runId) continue;
      const query = new URLSearchParams({ projectId, aoiVersionId, runId });
      map.addSource(id, { type: 'raster', tiles: [`${window.location.origin}/api/v1/population/tiles/${kind}/{z}/{x}/{y}?${query}`], tileSize: 256, maxzoom: 18, attribution: 'WorldPop/CIESIN2018 · population2020 · LOCAL RESEARCH ONLY' });
      map.addLayer({ id, type: 'raster', source: id, layout: { visibility: 'none' }, paint: { 'raster-opacity': .75, 'raster-resampling': 'nearest' } });
    }
    if (!map.getSource('population-overlap')) { map.addSource('population-overlap', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } }); map.addLayer({ id: 'population-overlap', type: 'fill', source: 'population-overlap', paint: { 'fill-color': ['interpolate', ['linear'], ['get', 'temperature'], 20, '#245a46', 40, '#d9cf73', 65, '#b53d2e'], 'fill-opacity': .6 }, layout: { visibility: 'none' } }); }
  }, [map, projectId, aoiVersionId, runId]);
  useEffect(() => { (map?.getSource('population-overlap') as import('maplibre-gl').GeoJSONSource | undefined)?.setData(overlap ?? { type: 'FeatureCollection', features: [] }); }, [map, overlap]);
  useEffect(() => {
    if (!map) return;
    for (const setting of layers.filter(l => l.id.startsWith('population-'))) if (map.getLayer(setting.id)) { map.setLayoutProperty(setting.id, 'visibility', runId && setting.visible ? 'visible' : 'none'); map.setPaintProperty(setting.id, setting.id === 'population-overlap' ? 'fill-opacity' : 'raster-opacity', setting.opacity); }
  }, [map, layers, runId]);
}
