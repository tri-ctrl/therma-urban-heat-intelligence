import { previewLayers } from './interventionLayers';
import type { components } from './api/generated';
export type Basemap = components['schemas']['BasemapConfiguration'];
export type GisKind = 'thermal' | 'optical' | 'cover' | 'persistence' | 'hotspot' | 'urban';
export type FeatureChoice = { kind: GisKind; runId: string; id: string };
export type LayerSetting = { id: string; title: string; group: string; visible: boolean; opacity: number; legend: string; kind?: GisKind };
export const interventionLayerIds = ['intervention-constraints-fill', 'intervention-constraints-line', 'intervention-constraints-point'];
export const initialLayers: LayerSetting[] = [
  ...previewLayers.slice().reverse().map(({ id, title, legend }) => ({ id, title, legend, visible: true, opacity: id === 'is-geometry' ? .84 : .75, group: 'Intervention simulation' })),
  { id: 'pedestrian-shaded', title: 'Modelled shaded segments', group: 'Pedestrian shading', visible: false, opacity: 1, legend: 'Solid dark teal: modelled building-shadow intersection at selected simulation time · PARTIAL' },
  { id: 'pedestrian-unresolved', title: 'Remaining unresolved segments', group: 'Pedestrian shading', visible: false, opacity: .9, legend: 'Dashed brown: shade conditions unresolved · includes unsupported geography and grade' },
  { id: 'pedestrian-infrastructure', title: 'Mapped pedestrian infrastructure', group: 'Pedestrian shading', visible: false, opacity: .65, legend: 'Blue: explicitly mapped pedestrian lines and foot-designated shared cycleways · OSM / ODbL' },
  { id: 'shadow-projected', title: 'Modelled building shadows', group: 'Shadow simulation', visible: false, opacity: .65, legend: 'Purple: modelled ground shadow from supported buildings · unioned, footprints excluded · PARTIAL; unmodelled areas UNKNOWN' },
  { id: 'shadow-eligible', title: 'Eligible shadow-casting buildings', group: 'Shadow simulation', visible: false, opacity: .75, legend: 'Teal: independently supported opaque vertical prisms · source heights, accuracy UNKNOWN' },
  { id: 'shadow-unknown', title: 'Unknown-height shadow context', group: 'Shadow simulation', visible: false, opacity: .7, legend: 'Grey: missing building heights; shadow contribution UNKNOWN, never zero' },
  { id: 'shadow-excluded', title: 'Excluded shadow-casting buildings', group: 'Shadow simulation', visible: false, opacity: .7, legend: 'Amber: known top but unsupported base/geometry; no fabricated casting support' },
  { id: 'mapped-vegetation', title: 'Mapped vegetation coverage', group: 'Vegetation', visible: false, opacity: .7, legend: 'Teal explicit vegetation-tagged polygons · m² / fraction of support · OSM snapshot · completeness UNKNOWN; no canopy inference' },
  { id: 'vegetation-parks', title: 'Parks & green-space context', group: 'Vegetation', visible: false, opacity: .55, legend: 'Sage park/garden/recreation-ground polygons · m² union · can contain hardscape; do not add to vegetation area' },
  { id: 'vegetation-gaps', title: 'Vegetation gap screening', group: 'Vegetation', visible: false, opacity: .55, legend: 'Amber100m cells: explicit-threshold descriptive candidates · UNKNOWN excluded · not approved planting locations' },
  { id: 'tree-inventory', title: 'Tree inventory · unavailable', group: 'Vegetation', visible: false, opacity: .7, legend: 'No retained individual tree objects; mapped tree count and actual count are distinct. No fabricated locations.' },
  { id: 'canopy-extent', title: 'Canopy extent · unavailable', group: 'Vegetation', visible: false, opacity: .7, legend: 'No suitable delineated crowns or canopy heights · indicators null · NDVI/parks/historical tree class cannot substitute' },
  { id: 'building-heights', title: 'Building source heights', group: 'Urban morphology', visible: false, opacity: .85, legend: '0–300m+ source-reported relative-ground height · light green→purple · unknown/base-unsupported grey footprints;3D only with supported base/top' },
  { id: 'building-availability', title: 'Building height availability', group: 'Urban morphology', visible: false, opacity: .8, legend: 'Teal: source height available · grey: unknown height · never infer height from levels' },
  { id: 'building-footprints', title: 'Building footprints', group: 'Urban morphology', visible: false, opacity: .65, legend: 'Teal BUILDING-tagged polygon footprints · OSM / ODbL · completeness UNKNOWN · zoom ≥13' },
  { id: 'building-density', title: 'Mapped building density', group: 'Urban morphology', visible: false, opacity: .6, legend: '0–500+ mapped records/km² · pale→blue ·250m EPSG6933 display bins clipped to selected support; bin counts not additive' },
  { id: 'population-count', title: 'Estimated population distribution', group: 'Population2020', visible: false, opacity: .75, legend: '0–10 estimated persons/native cell · light→teal · values above10 saturated · MODELLED2020 · NoData transparent' },
  { id: 'population-density', title: 'Population density', group: 'Population2020', visible: false, opacity: .75, legend: '0–1,500 estimated persons/km² of native cell · light→teal · higher values saturated · MODELLED2020' },
  { id: 'population-overlap', title: 'Descriptive thermal-population overlap', group: 'Population2020', visible: false, opacity: .65, legend: '20–65 °C on joint valid analytical support · population weights in Understand · single-date descriptive overlap only' },
  { id: 'lst-raster', title: 'LST raster', group: 'Surface temperature', visible: true, opacity: .85, legend: '20–65 °C · OBSERVED · native thermal 100 m' },
  { id: 'lst-qa', title: 'Thermal QA', group: 'Surface temperature', visible: false, opacity: 1, legend: 'Green: accepted · rust: missing · exact values in inspector', kind: 'thermal' },
  { id: 'vegetation-raster', title: 'NDVI raster', group: 'Vegetation', visible: false, opacity: .85, legend: '−1…1 unitless · OBSERVED · independent optical date' },
  { id: 'vegetation-qa', title: 'Optical QA', group: 'Vegetation', visible: false, opacity: 1, legend: 'Valid fraction · explicit missing reasons', kind: 'optical' },
  { id: 'cover', title: 'WorldCover 2021 historical context', group: 'Vegetation', visible: false, opacity: .65, legend: 'Historical class fractions · MODELLED · never contemporary canopy', kind: 'cover' },
  { id: 'persistence', title: 'Persistence cells', group: 'Exploratory hotspots', visible: false, opacity: .65, legend: '0–1 sampled-date persistence · ASSOCIATED · review pending', kind: 'persistence' },
  { id: 'hotspot', title: 'Hotspot components', group: 'Exploratory hotspots', visible: true, opacity: .7, legend: 'Rust outline · exploratory urban-relative component', kind: 'hotspot' },
  { id: 'urban', title: 'Urban objects & facilities', group: 'Mapped context', visible: false, opacity: .65, legend: 'Blue mapped objects · OSM / ODbL · completeness unknown · zoom ≥13', kind: 'urban' },
  { id: 'aoi', title: 'Study AOI boundary', group: 'Study', visible: true, opacity: 1, legend: 'Green boundary · immutable selected AOI version; approval status in metadata' },
  { id: 'context', title: 'Requested & clipped context', group: 'Study', visible: true, opacity: .7, legend: 'Dashed: requested · cyan: supported within approved AOI' },
  { id: 'intervention-constraints', title: 'Candidate constraints', group: 'Study', visible: true, opacity: .9, legend: 'Blue-grey: retained constraints nearby · rust: mapped conflict overlap · amber: context-only overlap.' },
  { id: 'proposal', title: 'Selected intervention geometry', group: 'Study', visible: true, opacity: .8, legend: 'Sand proposal footprint · USER PROPOSAL · no shadow or cooling inference' },
];
// Context and selected proposal outlines start above raster displays; users can reorder them.
initialLayers.sort((a, b) => ['intervention-constraints', 'context', 'proposal', 'aoi', 'hotspot', ...previewLayers.map(l => l.id)].includes(a.id) === ['intervention-constraints', 'context', 'proposal', 'aoi', 'hotspot', ...previewLayers.map(l => l.id)].includes(b.id) ? 0 : ['intervention-constraints', 'context', 'proposal', 'aoi', 'hotspot', ...previewLayers.map(l => l.id)].includes(a.id) ? -1 : 1);
export const categories = ['', 'BUILDING', 'ROAD', 'PEDESTRIAN_PATH', 'SCHOOL', 'HOSPITAL', 'BUS_STOP', 'PARK', 'OTHER'];
export const layerIds = (id: string) => id === 'intervention-constraints' ? interventionLayerIds : id === 'building-footprints' ? ['building-footprints', 'building-outline'] : id === 'building-heights' ? ['building-heights', 'building-extrusion', 'building-height-unknown'] : id === 'aoi' ? ['aoi-fill', 'aoi-border'] : id === 'urban' ? ['urban-fill', 'urban-line', 'urban-point'] : id === 'hotspot' ? ['hotspot', 'hotspot-hit'] : id === 'context' ? ['context-supported', 'context-requested'] : id === 'proposal' ? ['proposal-previous-fill', 'proposal-previous-line', 'proposal-previous-point', 'proposal-fill', 'proposal-line', 'proposal-point'] : [id];
export function moveLayer(layers: LayerSetting[], id: string, offset: number) {
  const next = layers.slice(); const index = next.findIndex(l => l.id === id); const target = index + offset;
  if (index >= 0 && target >= 0 && target < next.length) [next[index], next[target]] = [next[target], next[index]];
  return next;
}
