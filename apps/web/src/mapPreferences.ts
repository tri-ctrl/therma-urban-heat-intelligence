import { initialLayers, type LayerSetting, type FeatureChoice } from './gis';
export type Camera = { center: [number, number]; zoom: number; bearing: number; pitch: number };
export type MapPreferences = { camera?: Camera; basemap?: string; layers?: LayerSetting[]; left?: boolean; right?: boolean; leftWidth?: number; rightWidth?: number; selection?: Record<string, string>; feature?: FeatureChoice | null };
export const preferenceKey = (subject: string | undefined, project: string, aoi: string) => `therma:map:v3:${subject ?? 'unknown'}:${project}:${aoi}`;
export function selectionReferences(raw: unknown): Record<string, string> {
  if (!raw || typeof raw !== 'object') return {};
  const clean: Record<string, string> = {};
  for (const key of ['thermal', 'optical', 'hotspot', 'catalogue', 'component', 'object', 'proposal', 'population']) {
    const value = (raw as Record<string, unknown>)[key]; if (typeof value === 'string' && value.length <= 100 && /^[A-Za-z0-9_-]*$/.test(value)) clean[key] = value;
  }
  return clean;
}
export function readPreferences(key: string): MapPreferences {
  let raw: Record<string, unknown>; try { raw = JSON.parse(localStorage.getItem(key) ?? '{}'); if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return {}; } catch { return {}; }
  const clean: MapPreferences = {}; const number = (value: unknown, min: number, max: number) => typeof value === 'number' && Number.isFinite(value) && value >= min && value <= max;
  if (typeof raw.basemap === 'string' && /^[a-z][a-z0-9-]{0,63}$/.test(raw.basemap)) clean.basemap = raw.basemap;
  if (typeof raw.left === 'boolean') clean.left = raw.left; if (typeof raw.right === 'boolean') clean.right = raw.right;
  if (number(raw.leftWidth, 240, 400)) clean.leftWidth = raw.leftWidth as number; if (number(raw.rightWidth, 300, 520)) clean.rightWidth = raw.rightWidth as number;
  const camera = raw.camera as Camera | undefined;
  if (camera && Array.isArray(camera.center) && camera.center.length === 2 && number(camera.center[0], -180, 180) && number(camera.center[1], -85, 85) && number(camera.zoom, 0, 18) && number(camera.bearing, -360, 360) && number(camera.pitch, 0, 60)) clean.camera = { center: [camera.center[0], camera.center[1]], zoom: camera.zoom, bearing: camera.bearing, pitch: camera.pitch };
  if (Array.isArray(raw.layers)) {
    const seen = new Set<string>(); const layers: LayerSetting[] = [];
    for (const item of raw.layers.slice(0, initialLayers.length)) {
      const original = initialLayers.find(l => l.id === item?.id);
      if (original && !seen.has(original.id)) { seen.add(original.id); layers.push({ ...original, visible: typeof item.visible === 'boolean' ? item.visible : original.visible, opacity: number(item.opacity, 0, 1) ? item.opacity : original.opacity }); }
    }
    clean.layers = [...layers, ...initialLayers.filter(l => !seen.has(l.id))];
  }
  clean.selection = selectionReferences(raw.selection);
  const feature = raw.feature as FeatureChoice | null;
  if (feature && ['thermal', 'optical', 'cover', 'persistence', 'hotspot', 'urban'].includes(feature.kind) && typeof feature.runId === 'string' && typeof feature.id === 'string' && feature.runId.length <= 100 && feature.id.length <= 100) clean.feature = { kind: feature.kind, runId: feature.runId, id: feature.id };
  return clean;
}
export function writePreferences(key: string, patch: MapPreferences) {
  try {
    const clean = { ...readPreferences(key), ...patch };
    // Write only the explicit display/reference whitelist, never arbitrary caller fields or tokens.
    localStorage.setItem(key, JSON.stringify({ camera: clean.camera, basemap: clean.basemap, layers: clean.layers?.map(({ id, visible, opacity }) => ({ id, visible, opacity })), left: clean.left, right: clean.right, leftWidth: clean.leftWidth, rightWidth: clean.rightWidth, selection: selectionReferences(clean.selection), feature: clean.feature ? { kind: clean.feature.kind, runId: clean.feature.runId, id: clean.feature.id } : null }));
  } catch { /* Private/disabled storage retains an in-memory workspace. */ }
}
