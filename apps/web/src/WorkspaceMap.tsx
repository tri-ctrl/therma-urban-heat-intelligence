import { useEffect, useRef, useState } from 'react';
import maplibregl, { type GeoJSONSource, type Map as LibreMap } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import type { VegetationLayer } from './VegetationLayers';
import type { HeatLayer } from './HeatLayers';
import { tileRequest } from './tileRequest';
import type { components } from './api/generated';
type Aoi = components['schemas']['AoiVersion'];
type Position = [number, number];

export function WorkspaceMap({ aois, selected, onSelect, drawing, vertices, onVertex, heatLayer, vegetationLayer, baselineGeometry, proposalGeometry, previousGeometry, intervention = false, onReady, autoZoomBaseline = true, basemapId }: {
  aois: Aoi[]; selected: string | null; onSelect: (id: string) => void;
  heatLayer?: HeatLayer | null;
  vegetationLayer?: VegetationLayer | null;
  drawing: boolean; vertices: Position[]; onVertex: (position: Position) => void;
  baselineGeometry?: components['schemas']['UrbanObjectGeometry']; proposalGeometry?: components['schemas']['Geometry'] | null; intervention?: boolean;
  onReady?: (map: LibreMap) => void;
  autoZoomBaseline?: boolean;
  previousGeometry?: components['schemas']['Geometry'] | null;
  basemapId?: string;
}) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<LibreMap | null>(null);
  const loadedVegetation = useRef<string | null>(null);
  const loadedRun = useRef<string | null>(null);
  const callbacks = useRef({ onSelect, drawing, onVertex });
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  callbacks.current = { onSelect, drawing, onVertex };
  useEffect(() => setFailed(false), [basemapId, heatLayer?.runId, vegetationLayer?.runId]);
  useEffect(() => {
    if (!container.current) return;
    let instance: LibreMap;
    try {
      instance = new maplibregl.Map({ container: container.current, center: [54.405, 24.49], zoom: 12,
        attributionControl: false, transformRequest: tileRequest, style: { version: 8, sources: {}, layers: [{ id: 'background', type: 'background', paint: { 'background-color': '#eef3ec' } }] } });
      map.current = instance;
      instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');
      instance.on('load', () => {
        instance.addSource('aois', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
        instance.addLayer({ id: 'aoi-fill', type: 'fill', source: 'aois', paint: {
          'fill-color': ['case', ['get', 'selected'], '#245a46', '#739d82'], 'fill-opacity': 0.4 } });
        instance.addLayer({ id: 'aoi-border', type: 'line', source: 'aois', paint: { 'line-color': '#245a46', 'line-width': 3 } });
        instance.addSource('draft', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
        instance.addLayer({ id: 'draft-line', type: 'line', source: 'draft', paint: { 'line-color': '#a3492e', 'line-width': 3 } });
        instance.addLayer({ id: 'draft-vertices', type: 'circle', source: 'draft', filter: ['==', '$type', 'Point'], paint: { 'circle-color': '#a3492e', 'circle-radius': 5 } });
        for (const id of ['baseline-object', 'proposal', 'proposal-previous']) {
          instance.addSource(id, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
          const color = id === 'proposal' ? '#a3492e' : id === 'proposal-previous' ? '#176b82' : '#245a46';
          instance.addLayer({ id: `${id}-fill`, type: 'fill', source: id, paint: { 'fill-color': color, 'fill-opacity': .2 } });
          instance.addLayer({ id: `${id}-line`, type: 'line', source: id, paint: { 'line-color': color, 'line-width': 3 } });
          instance.addLayer({ id: `${id}-point`, type: 'circle', source: id, filter: ['==', '$type', 'Point'], paint: { 'circle-color': color, 'circle-radius': 5 } });
        }
        setReady(true); onReady?.(instance);
      });
      instance.on('click', event => {
        const current = callbacks.current;
        if (current.drawing) current.onVertex([Number(event.lngLat.lng.toFixed(7)), Number(event.lngLat.lat.toFixed(7))]);
        else {
          const hit = instance.queryRenderedFeatures(event.point, { layers: ['aoi-fill'] })[0];
          if (hit?.properties?.id) current.onSelect(String(hit.properties.id));
        }
      });
      const camera = () => { if (container.current) container.current.dataset.camera = JSON.stringify({ center: instance.getCenter().toArray(), zoom: instance.getZoom(), bearing: instance.getBearing(), pitch: instance.getPitch() }); };
      instance.on('moveend', camera);
      instance.on('idle', () => { camera(); if (container.current) container.current.dataset.mapIdle = 'true'; });
      instance.on('sourcedataloading', () => { if (container.current) container.current.dataset.mapIdle = 'false'; });
      instance.on('error', () => setFailed(true));
      const resize = new ResizeObserver(() => instance.resize());
      resize.observe(container.current);
      return () => { resize.disconnect(); instance.remove(); map.current = null; };
    } catch { setFailed(true); }
  }, []);
  useEffect(() => {
    const instance = map.current;
    if (!instance || !ready) return;
    (instance.getSource('aois') as GeoJSONSource).setData({ type: 'FeatureCollection', features: aois.map(aoi => ({
      type: 'Feature', properties: { id: aoi.aoiId, selected: aoi.aoiId === selected }, geometry: aoi.geometry })) });
  }, [aois, selected, ready]);
  useEffect(() => {
    if (!ready || !map.current) return;
    const features: GeoJSON.Feature[] = vertices.map(coordinates => ({ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates } }));
    if (vertices.length > 1) features.push({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: vertices } });
    (map.current.getSource('draft') as GeoJSONSource).setData({ type: 'FeatureCollection', features });
  }, [vertices, ready]);
  useEffect(() => {
    if (!ready || !map.current) return;
    for (const [id, geometry] of [['baseline-object', baselineGeometry], ['proposal', proposalGeometry], ['proposal-previous', previousGeometry]] as const) {
      (map.current.getSource(id) as GeoJSONSource).setData({ type: 'FeatureCollection', features: geometry ? [{ type: 'Feature', properties: {}, geometry }] : [] });
    }
  }, [baselineGeometry, proposalGeometry, previousGeometry, ready]);
  useEffect(() => {
    if (!ready || !map.current || !baselineGeometry || !autoZoomBaseline) return;
    const bounds = new maplibregl.LngLatBounds();
    function extend(c: unknown) {
      if (!Array.isArray(c)) return;
      if (typeof c[0] === 'number') bounds.extend(c as Position); else c.forEach(extend);
    }
    extend(baselineGeometry.coordinates);
    map.current.fitBounds(bounds, { padding: 60, maxZoom: 18, duration: 0 });
  }, [baselineGeometry, ready, autoZoomBaseline]);
  useEffect(() => {
    const aoi = aois.find(item => item.aoiId === selected);
    if (!aoi || !ready || !map.current) return;
    const bounds = new maplibregl.LngLatBounds();
    function extend(coordinates: unknown) {
      if (!Array.isArray(coordinates)) return;
      if (typeof coordinates[0] === 'number') bounds.extend(coordinates as Position);
      else coordinates.forEach(extend);
    }
    extend(aoi.geometry.coordinates);
    map.current.fitBounds(bounds, { padding: 60, maxZoom: 16, duration: 0 });
  }, [aois, selected, ready]);
  useEffect(() => {
    const instance = map.current;
    if (!ready || !instance) return;
    const run = heatLayer ? `${heatLayer.projectId}:${heatLayer.runId}` : null;
    if (loadedRun.current !== run) {
      for (const id of ['lst-qa', 'lst-raster']) if (instance.getLayer(id)) instance.removeLayer(id);
      for (const id of ['lst-cells', 'lst-cog']) if (instance.getSource(id)) instance.removeSource(id);
      loadedRun.current = run;
    }
    if (!heatLayer?.raster && instance.getSource('lst-cog')) { instance.removeLayer('lst-raster'); instance.removeSource('lst-cog'); }
    if (!heatLayer?.vector && instance.getSource('lst-cells')) { instance.removeLayer('lst-qa'); instance.removeSource('lst-cells'); }
    if (!heatLayer) return;
    const query = `?projectId=${heatLayer.projectId}&runId=${heatLayer.runId}`;
    const base = `${window.location.origin}/api/v1/tiles`;
    if (heatLayer.raster && !instance.getSource('lst-cog')) {
      instance.addSource('lst-cog', { type: 'raster', tiles: [`${base}/raster/{z}/{x}/{y}${query}`], tileSize: 256, minzoom: 0, maxzoom: 18 });
      instance.addLayer({ id: 'lst-raster', type: 'raster', source: 'lst-cog', paint: { 'raster-opacity': 0.85, 'raster-resampling': 'nearest', 'raster-fade-duration': 0 } }, 'aoi-border');
    }
    if (heatLayer.vector && !instance.getSource('lst-cells')) {
      instance.addSource('lst-cells', { type: 'vector', tiles: [`${base}/vector/{z}/{x}/{y}${query}`], minzoom: 0, maxzoom: 18 });
      instance.addLayer({ id: 'lst-qa', type: 'line', source: 'lst-cells', 'source-layer': 'lst_cells', paint: { 'line-width': 1, 'line-color': ['case', ['has', 'null_reason'], '#8a442a', '#245a46'] } });
    }
  }, [ready, heatLayer]);
  useEffect(() => {
    const instance = map.current;
    if (!ready || !instance) return;
    const run = vegetationLayer ? `${vegetationLayer.projectId}:${vegetationLayer.runId}` : null;
    if (loadedVegetation.current !== run) {
      for (const id of ['vegetation-qa', 'vegetation-raster']) if (instance.getLayer(id)) instance.removeLayer(id);
      for (const id of ['vegetation-cells', 'vegetation-cog']) if (instance.getSource(id)) instance.removeSource(id);
      loadedVegetation.current = run;
    }
    if (!vegetationLayer?.raster && instance.getSource('vegetation-cog')) { instance.removeLayer('vegetation-raster'); instance.removeSource('vegetation-cog'); }
    if (!vegetationLayer?.vector && instance.getSource('vegetation-cells')) { instance.removeLayer('vegetation-qa'); instance.removeSource('vegetation-cells'); }
    if (!vegetationLayer) return;
    const query = `?projectId=${vegetationLayer.projectId}&runId=${vegetationLayer.runId}`;
    const base = `${window.location.origin}/api/v1/tiles`;
    if (vegetationLayer.raster && !instance.getSource('vegetation-cog')) {
      instance.addSource('vegetation-cog', { type: 'raster', tiles: [`${base}/raster/{z}/{x}/{y}${query}`], tileSize: 256, minzoom: 0, maxzoom: 18 });
      instance.addLayer({ id: 'vegetation-raster', type: 'raster', source: 'vegetation-cog', paint: { 'raster-opacity': 0.85, 'raster-resampling': 'nearest', 'raster-fade-duration': 0 } }, 'aoi-border');
    }
    if (vegetationLayer.vector && !instance.getSource('vegetation-cells')) {
      instance.addSource('vegetation-cells', { type: 'vector', tiles: [`${base}/vector/{z}/{x}/{y}${query}`], minzoom: 0, maxzoom: 18 });
      instance.addLayer({ id: 'vegetation-qa', type: 'line', source: 'vegetation-cells', 'source-layer': 'vegetation_cells', paint: { 'line-width': 1, 'line-color': ['case', ['has', 'null_reason'], '#8a442a', '#245a46'] } });
    }
  }, [ready, vegetationLayer]);
  return <>
    <div ref={container} className="project-map" role="region" aria-label={intervention ? 'Intervention geometry map' : 'AOI map'} data-map-ready={ready && !failed} />
    <p className="muted">{intervention ? 'MapLibre · WGS84 · Green: retained mapped object. Sand: proposal. Coordinate and GeoJSON editors provide map alternatives. Proposal geometry is not an observation or feasibility assessment.' : `MapLibre · WGS84 boundaries · ${heatLayer ? 'Published observed LST and QA · 100 m.' : 'No heat layer selected.'} Select an AOI using the list below.`}</p>
    {failed && <div role="status" className="map-retry">Map or tile unavailable. Use coordinate and table alternatives.
      <button disabled={!map.current} onClick={() => { setFailed(false); for (const [id, source] of Object.entries(map.current?.getStyle().sources ?? {})) if (source.type === 'raster' || source.type === 'vector') map.current?.refreshTiles(id); }}>Retry map tiles</button></div>}
  </>;
}
