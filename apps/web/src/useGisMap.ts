import { useEffect, useRef } from 'react';
import maplibregl, { type Map as LibreMap, type GeoJSONSource, type StyleSpecification, type LayerSpecification } from 'maplibre-gl';
import { layerIds, type Basemap, type FeatureChoice, type GisKind, type LayerSetting } from './gis';
export type MapGeometry = GeoJSON.Geometry | null;
const pedestrianLayers = ['pedestrian-shaded', 'pedestrian-unresolved', 'pedestrian-infrastructure'];
const empty: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] };
export function zoomGeometry(map: LibreMap | null, geometry: MapGeometry) {
  if (!map || !geometry || !('coordinates' in geometry)) return;
  const bounds = new maplibregl.LngLatBounds();
  function visit(c: unknown) { if (Array.isArray(c)) { if (typeof c[0] === 'number') bounds.extend(c as [number, number]); else c.forEach(visit); } }
  visit(geometry.coordinates); if (!bounds.isEmpty()) map.fitBounds(bounds, { padding: 45, maxZoom: 17, duration: 0 });
}
type Options = {
  projectId: string; aoiVersionId: string; runs: Partial<Record<GisKind, string>>; category: string;
  layers: LayerSetting[]; basemap?: Basemap; selected: MapGeometry; context: { requested: MapGeometry; supported: MapGeometry } | null;
  temporary: MapGeometry; identify: (features: FeatureChoice[], coordinates: [number, number], proposal: boolean) => void;
  drawing?: boolean;
};
export function useGisMap(map: LibreMap | null, options: Options) {
  const live = useRef(options); live.current = options;
  const runKey = JSON.stringify(options.runs);
  const baseKey = JSON.stringify(options.basemap);
  useEffect(() => {
    if (!map) return;
    for (const id of ['gis-selected', 'gis-temporary', 'gis-hover', 'context-requested', 'context-supported']) {
      if (map.getSource(id)) continue;
      map.addSource(id, { type: 'geojson', data: empty });
      map.addLayer({ id, type: 'line', source: id, paint: { 'line-width': id === 'gis-selected' ? 4 : 2, 'line-color': id === 'gis-selected' ? '#f8b348' : id === 'context-supported' ? '#176b82' : '#577eaa', ...(id === 'context-requested' ? { 'line-dasharray': [3, 2] } : {}) } });
      if (id === 'gis-selected' || id === 'gis-temporary' || id === 'gis-hover') map.addLayer({ id: `${id}-point`, type: 'circle', source: id, filter: ['==', '$type', 'Point'], paint: { 'circle-radius': 7, 'circle-color': id === 'gis-hover' ? '#577eaa' : '#f8b348', 'circle-stroke-width': 2, 'circle-stroke-color': '#243b32' } });
    }
    const candidates = (point: maplibregl.PointLike) => {
      const choices: FeatureChoice[] = []; const seen = new Set<string>();
      const layers = [...pedestrianLayers, 'shadow-eligible', 'shadow-unknown', 'shadow-excluded', 'mapped-vegetation', 'vegetation-parks', 'vegetation-gaps', 'building-extrusion', 'building-heights', 'building-availability', 'building-footprints', 'building-height-unknown', 'facility-comparison-markers', 'urban-point', 'urban-line', 'urban-fill', 'hotspot', 'hotspot-hit', 'persistence', 'cover', 'thermal-identify', 'optical-identify'].filter(id => map.getLayer(id));
      for (const hit of map.queryRenderedFeatures(point, { layers })) {
        const kind = (hit.layer.id === 'vegetation-gaps' ? hit.properties?.kind : ['mapped-vegetation','vegetation-parks'].includes(hit.layer.id) || hit.layer.id.startsWith('building-') || hit.layer.id.startsWith('shadow-') || hit.layer.id.startsWith('pedestrian-') || hit.layer.id.startsWith('urban') || hit.layer.id === 'facility-comparison-markers' ? 'urban' : hit.layer.id.split('-')[0]) as GisKind;
        const id = String(hit.properties?.id ?? ''); const runId = live.current.runs[kind];
        if (id && runId && !seen.has(`${kind}:${id}`)) { choices.push({ kind, runId, id }); seen.add(`${kind}:${id}`); }
        if (choices.length === 20) break;
      }
      return choices;
    };
    const click = (event: maplibregl.MapMouseEvent) => {
      if (live.current.drawing) return;
      const proposalLayers = ['proposal-fill', 'proposal-line', 'proposal-point'].filter(id => map.getLayer(id) && map.getLayoutProperty(id, 'visibility') !== 'none');
      const proposal = proposalLayers.length > 0 && map.queryRenderedFeatures(event.point, { layers: proposalLayers }).length > 0;
      live.current.identify(candidates(event.point).slice(0, proposal ? 19 : 20), [event.lngLat.lng, event.lngLat.lat], proposal);
    };
    const clearHover = () => {
      (map.getSource('gis-hover') as GeoJSONSource).setData(empty);
      map.getCanvas().style.cursor = ''; map.getCanvas().title = '';
    };
    const hover = (event: maplibregl.MapMouseEvent) => {
      if (live.current.drawing) { clearHover(); return; }
      const layers = [...pedestrianLayers, 'mapped-vegetation','vegetation-parks','vegetation-gaps','building-extrusion', 'building-heights', 'building-availability', 'building-footprints', 'building-height-unknown', 'urban-fill', 'urban-line', 'urban-point', 'hotspot', 'hotspot-hit', 'persistence', 'thermal-identify', 'optical-identify'].filter(id => map.getLayer(id));
      const hit = map.queryRenderedFeatures(event.point, { layers })[0];
      if (!hit) { clearHover(); return; }
      (map.getSource('gis-hover') as GeoJSONSource).setData({ type: 'FeatureCollection', features: [{ type: 'Feature', properties: {}, geometry: hit.geometry }] });
      const p = hit.properties;
      const label = hit.layer.id.startsWith('pedestrian-')
        ? `Mapped pedestrian segment · ${p.sourceId} · ${hit.layer.id === 'pedestrian-shaded' ? 'modelled building shadow' : 'shade conditions unresolved or partial'}`
        : ['mapped-vegetation','vegetation-parks'].includes(hit.layer.id) ? `Mapped ${hit.layer.id === 'mapped-vegetation' ? 'vegetation' : 'park context'} · ${p.source_id} · canopy unknown` : hit.layer.id === 'vegetation-gaps' ? `Descriptive screening candidate · ${p.id} · not an approved planting location` : hit.layer.id.startsWith('building-') ? `Mapped building · ${p.source_id} · ${p.height_m == null ? 'height unknown' : `${p.height_m}m source-reported`} · ${p.extrusion_null_reason ?? 'supported base/top'}` : hit.layer.id.startsWith('urban') ? `Mapped object · ${p.source_id ?? 'source details on click'}`
        : hit.layer.id.startsWith('hotspot') ? 'Exploratory hotspot'
        : hit.layer.id === 'persistence' ? `Sampled-date persistence · ${p.persistence ?? 'unavailable'}`
        : `${hit.layer.id.startsWith('thermal') ? 'Observed LST' : 'Observed NDVI'} · ${p.value ?? 'unavailable'} ${hit.layer.id.startsWith('thermal') ? '°C' : '(unitless)'}`;
      map.getCanvas().style.cursor = 'pointer'; map.getCanvas().title = `${label} · Click for source, date and QA`;
    };
    map.on('click', click); map.on('mousemove', hover); map.getCanvas().addEventListener('mouseleave', clearHover);
    return () => { map.off('click', click); map.off('mousemove', hover); map.getCanvas().removeEventListener('mouseleave', clearHover); };

  }, [map]);
  useEffect(() => {
    if (!map) return;
    const base = options.basemap;
    for (const l of map.getStyle().layers ?? []) if (l.id.startsWith('basemap-')) map.removeLayer(l.id);
    for (const id of Object.keys(map.getStyle().sources ?? {})) if (id.startsWith('basemap-')) map.removeSource(id);
    map.setPaintProperty('background', 'background-color', base?.color ?? '#eef3ec');
    if (!base || base.kind === 'BACKGROUND') return;
    const before = 'aoi-fill';
    if (base.kind === 'STYLE' && base.style) {
      const style = base.style as unknown as StyleSpecification;
      for (const [id, source] of Object.entries(style.sources)) if (source.type === 'raster' || source.type === 'vector') map.addSource(`basemap-${id}`, { ...source, attribution: base.attribution });
      for (const layer of style.layers) map.addLayer({ ...layer, id: `basemap-${layer.id}`, ...('source' in layer ? { source: `basemap-${layer.source}` } : {}) } as LayerSpecification, before);
    } else if (base.url) {
      const vector = base.kind === 'VECTOR';
      map.addSource('basemap-source', vector ? { type: 'vector', tiles: [base.url], attribution: base.attribution, minzoom: base.minZoom, maxzoom: base.maxZoom } : { type: 'raster', tiles: [base.url], tileSize: 256, attribution: base.attribution, minzoom: base.minZoom, maxzoom: base.maxZoom });
      map.addLayer(vector ? { id: 'basemap-vector', type: 'line', source: 'basemap-source', 'source-layer': base.sourceLayer!, paint: { 'line-color': '#92a59c', 'line-width': 1 } } : { id: 'basemap-raster', type: 'raster', source: 'basemap-source' }, before);
    }
  }, [map, baseKey]);
  useEffect(() => {
    if (!map) return;
    (map.getSource('gis-hover') as GeoJSONSource).setData(empty); map.getCanvas().title = '';
    for (const kind of ['thermal', 'optical', 'cover', 'persistence', 'hotspot', 'urban'] as GisKind[]) {
      const ids = kind === 'urban' ? ['urban-fill', 'urban-line', 'urban-point'] : kind === 'hotspot' ? ['hotspot', 'hotspot-hit'] : kind === 'thermal' || kind === 'optical' ? [`${kind}-identify`] : [kind];
      for (const id of ids) if (map.getLayer(id)) map.removeLayer(id);
      const source = `gis-${kind}`; if (map.getSource(source)) map.removeSource(source);
      const run = live.current.runs[kind]; if (!run) continue;
      const query = new URLSearchParams({ projectId: live.current.projectId, aoiVersionId: live.current.aoiVersionId, runId: run, category: kind === 'urban' ? live.current.category : '' });
      map.addSource(source, { type: 'vector', tiles: [`${window.location.origin}/api/v1/gis/tiles/${kind}/{z}/{x}/{y}?${query}`], minzoom: kind === 'urban' ? 13 : 0, maxzoom: 18 });
      const common = { source, 'source-layer': 'features' };
      if (kind === 'urban') {
        map.addLayer({ ...common, id: 'urban-fill', type: 'fill', filter: ['==', '$type', 'Polygon'], paint: { 'fill-color': '#4c7b9f', 'fill-opacity': .4 } });
        map.addLayer({ ...common, id: 'urban-line', type: 'line', paint: { 'line-color': '#3a6989', 'line-width': 1.4 } });
        map.addLayer({ ...common, id: 'urban-point', type: 'circle', filter: ['==', '$type', 'Point'], paint: { 'circle-color': '#3a6989', 'circle-radius': 5 } });
      } else if (kind === 'hotspot') {
        map.addLayer({ ...common, id: kind, type: 'line', paint: { 'line-color': '#ac472c', 'line-width': 3 } });
        map.addLayer({ ...common, id: 'hotspot-hit', type: 'fill', paint: { 'fill-color': '#ac472c', 'fill-opacity': 0 } });
      } else map.addLayer({ ...common, id: ids[0], type: 'fill', paint: { 'fill-color': kind === 'cover' ? ['match', ['get', 'dominant_class'], '10', '#277845', '20', '#b29e52', '30', '#91bd62', '40', '#d6b46b', '50', '#bb7665', '60', '#d7ceac', '70', '#eeeeee', '80', '#658fb8', '90', '#7aafaa', '95', '#519a89', '100', '#b9c89c', '#bfc3c1'] : kind === 'persistence' ? ['case', ['has', 'persistence'], ['interpolate', ['linear'], ['get', 'persistence'], 0, '#e8dcbe', 1, '#ad442d'], '#bfc3c1'] : '#245a46', 'fill-opacity': kind === 'thermal' || kind === 'optical' ? 0 : .5 } });
    }
  }, [map, options.projectId, options.aoiVersionId, runKey, options.category]);
  useEffect(() => {
    if (!map) return;
    for (const setting of options.layers.slice().reverse()) for (const id of layerIds(setting.id)) {
      const layer = map.getLayer(id); if (!layer || id.startsWith('is-')) continue;
      map.setLayoutProperty(id, 'visibility', setting.visible ? 'visible' : 'none');
      const property = layer.type === 'raster' ? 'raster-opacity' : layer.type === 'fill-extrusion' ? 'fill-extrusion-opacity' : layer.type === 'fill' ? 'fill-opacity' : layer.type === 'circle' ? 'circle-opacity' : 'line-opacity';
      if (setting.id !== 'intervention-constraints') map.setPaintProperty(id, property, setting.opacity * (id === 'aoi-fill' ? .08 : id === 'hotspot-hit' ? 0 : id.startsWith('proposal') && id.endsWith('-fill') ? .25 : 1)); map.moveLayer(id);
    }
    for (const id of ['thermal-identify', 'optical-identify']) if (map.getLayer(id)) {
      const prefix = id.startsWith('thermal') ? 'lst' : 'vegetation';
      const visible = options.layers.some(l => (l.id === `${prefix}-raster` || l.id === `${prefix}-qa`) && l.visible);
      map.setLayoutProperty(id, 'visibility', visible ? 'visible' : 'none');
    }
    for (const id of ['gis-hover', 'gis-hover-point', 'gis-selected', 'gis-selected-point', 'gis-temporary', 'gis-temporary-point']) if (map.getLayer(id)) map.moveLayer(id);
  }, [map, options.layers, runKey, options.category]);
  useEffect(() => {
    if (!map) return;
    for (const [id, geometry] of [['gis-selected', options.selected], ['gis-temporary', options.temporary], ['context-requested', options.context?.requested], ['context-supported', options.context?.supported]] as const) {
      (map.getSource(id) as GeoJSONSource | undefined)?.setData(geometry ? { type: 'FeatureCollection', features: [{ type: 'Feature', properties: {}, geometry }] } : empty);
    }
  }, [map, options.selected, options.temporary, options.context]);
}
