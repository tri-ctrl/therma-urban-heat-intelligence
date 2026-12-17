/** Explicit SYNTHETIC fixtures for engineering behavior only. */
import { act, render, renderHook, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { StudyProvider, useStudy } from './StudyContext';
import { UrbanMorphologyPanel, useMorphology, useMorphologyMap, MorphologyCamera } from './UrbanMorphology';
import { FeatureInspector } from './GisPanels';
import { initialLayers } from './gis';
vi.mock('./identity', () => ({ identity: { subject: 'SYNTHETIC-member' }, accessToken: async () => 'SYNTHETIC-token' }));
const geometry = { type: 'Polygon', coordinates: [[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.4]]] };
const headers = { 'Content-Type': 'application/json' };
const metric = { mean: null, validCoverageFraction: 0, nullReason: 'NO_VALID_PUBLISHED_CELL_SUPPORT' };
const result = { statistics: { mappedBuildingCount: 0, buildingDensityPerKm2: 0, footprintUnionAreaM2: 0, builtUpRatio: 0, knownHeightCount: 0, unknownHeightCount: 0, heightCountCoverageFraction: null, heightFootprintCoverageFraction: null, extrudableCount: 0, heightMinimumM: null, heightMaximumM: null, heightMedianM: null, heightMeanM: null, boundaryClippedCount: 0, overlapRemovedAreaM2: 0 }, requestedAreaM2: 100, supportedAreaM2: 50, aoiCoverageFraction: .5, supportedGeometry: geometry, status: 'PARTIAL', sources: { buildings: { summary: { snapshotAt: 'SYNTHETIC-2026' } } }, heightDistribution: [{ bin: 'UNKNOWN', count: 0 }], densityGrid: { type: 'FeatureCollection', features: [] }, descriptiveContext: { lst: { region: metric, mappedFootprints: metric }, ndvi: { region: metric, mappedFootprints: metric } }, limitations: ['SYNTHETIC engineering fixture only'] };
const normal = async (r: Request) => new Response(JSON.stringify(r.url.includes('/study/snapshot') ? { thermal: [], vegetation: [], hotspots: [], catalogues: [{ runId: 'SYNTHETIC-catalogue' }] } : r.url.includes('/gis/features') ? { items: [], nextCursor: null } : result), { headers });
const fetcher = vi.fn(normal);
beforeEach(() => { localStorage.clear();sessionStorage.clear();fetcher.mockClear();fetcher.mockImplementation(normal);vi.stubGlobal('fetch',fetcher); });
afterEach(() => vi.unstubAllGlobals());
function Consumer() {
  const study = useStudy();const state = useMorphology(true,null,null,'');
  return <><button onClick={() => study.select({ catalogue: 'SYNTHETIC-other' })}>Other catalogue</button><UrbanMorphologyPanel state={state} map={null} choice={null} choose={() => {}} populationAvailable={false} /></>;
}
it('distinguishes mapped zero, unknown total/height and partial support without absence or causation claims', async () => {
  render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer /></StudyProvider>);
  await screen.findByText('0 · total buildings unknown');expect(screen.getByText('0 mapped records/km² of AOI support')).toBeVisible();
  expect(screen.getByText(/Min Unknown · median Unknown/)).toBeVisible();expect(screen.getByText('Partial geographic support')).toBeVisible();
  expect(screen.getByText(/NDVI is not measured canopy cover/)).toBeVisible();
  const request = fetcher.mock.calls.find(([r]) => r.url.endsWith('/gis/morphology'))![0];
  expect(await request.clone().json()).toMatchObject({ catalogueRunId: 'SYNTHETIC-catalogue', populationRunId: null, purpose: 'RESEARCH' });
});
it('keeps unsupported geographic selection explicit and does not send a substitute AOI request', async () => {
  render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer /></StudyProvider>);
  await screen.findByText('0 · total buildings unknown');const before = fetcher.mock.calls.filter(([r]) => r.url.endsWith('/gis/morphology')).length;
  await userEvent.selectOptions(screen.getByLabelText('Morphology analysis area'),'polygon');
  expect(await screen.findByText(/Draw or enter a polygon/)).toBeVisible();expect(screen.queryByText('0 · total buildings unknown')).toBeNull();
  expect(fetcher.mock.calls.filter(([r]) => r.url.endsWith('/gis/morphology'))).toHaveLength(before);
});
it('aborts outdated catalogue analysis and never displays late values from another scope', async () => {
  let obsolete: Request | undefined, resolve: ((r: Response) => void) | undefined;
  fetcher.mockImplementation(async r => { if (r.url.endsWith('/gis/morphology') && !obsolete) { obsolete=r;return new Promise<Response>(done => { resolve=done; }); }return normal(r); });
  render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer /></StudyProvider>);
  await waitFor(() => expect(obsolete).toBeDefined());await userEvent.click(screen.getByText('Other catalogue'));await screen.findByText('0 · total buildings unknown');
  expect(obsolete!.signal.aborted).toBe(true);
  await act(async () => resolve!(new Response(JSON.stringify({ ...result, statistics: { ...result.statistics, mappedBuildingCount: 9999 } }), { headers })));
  expect(screen.queryByText(/9,999 · total/)).toBeNull();
});
it('uses only supported MVT heights/bases for extrusion and preserves unknown footprints in3D', () => {
  const definitions = new Map<string,unknown>();const sources = new Set<string>();
  const map = { getLayer: vi.fn((id:string) => definitions.get(id)),removeLayer:vi.fn(),getSource:vi.fn((id:string) => sources.has(id)?{setData:vi.fn()}:undefined),removeSource:vi.fn(),addSource:vi.fn((id:string)=>sources.add(id)),addLayer:vi.fn((l:{id:string})=>definitions.set(l.id,l)),moveLayer:vi.fn(),setLayoutProperty:vi.fn(),setPaintProperty:vi.fn() };
  const layers=initialLayers.map(l => ({...l,visible:l.id==='building-heights'}));
  const view=renderHook(({threeD})=>useMorphologyMap(map as never,'SYNTHETIC-project','SYNTHETIC-aoi','SYNTHETIC-catalogue',layers,null,threeD),{initialProps:{threeD:true}});
  expect(definitions.get('building-extrusion')).toMatchObject({ type:'fill-extrusion',filter:['all',['==',['get','extrudable'],true],['>',['get','height_m'],0]],paint:{'fill-extrusion-height':['get','height_m'],'fill-extrusion-base':['get','base_m']} });
  expect(map.setLayoutProperty).toHaveBeenCalledWith('building-height-unknown','visibility','visible');expect(map.setLayoutProperty).toHaveBeenCalledWith('building-extrusion','visibility','visible');
  view.rerender({threeD:false});expect(map.setLayoutProperty).toHaveBeenCalledWith('building-density','visibility','none');expect(map.setLayoutProperty).toHaveBeenCalledWith('building-extrusion','visibility','none');
});
it('camera controls change pitch/rotation, select2D/3D and reset the study camera', async () => {
  const mode=vi.fn(),map={ getPitch:()=>0,getBearing:()=>0,on:vi.fn(),off:vi.fn(),easeTo:vi.fn<(value:unknown)=>void>(),jumpTo:vi.fn<(value:unknown)=>void>(),fitBounds:vi.fn<(value:unknown, options:unknown)=>void>() };
  render(<MorphologyCamera map={map as never} geometry={geometry as never} threeD={false} setThreeD={mode} />);
  await userEvent.click(screen.getByRole('button',{name:'3D'}));expect(mode).toHaveBeenCalledWith(true);expect(map.easeTo).toHaveBeenCalledWith({pitch:50,duration:0});
  await userEvent.click(screen.getByText('Camera'));await userEvent.click(screen.getByRole('button',{name:'Reset camera'}));expect(map.jumpTo).toHaveBeenCalledWith({pitch:0,bearing:0});expect(map.fitBounds).toHaveBeenCalled();
});
it('building inspector shows stable source identity, unknown height and retained levels without conversion', async () => {
  fetcher.mockImplementation(async () => new Response(JSON.stringify({ items:[{id:'SYNTHETIC-building',geometry,source_id:'SYNTHETIC:way:1',tags:{name:'SYNTHETIC Building',building:'yes'},levels:6,height_m:null,height_class:'UNKNOWN',height_null_reason:'HEIGHT_UNKNOWN_LEVELS_NOT_CONVERTED',extrudable:false,extrusion_null_reason:'HEIGHT_UNKNOWN',footprint_area_m2:100}],sourceSummary:{snapshotAt:'SYNTHETIC snapshot'} }),{headers}));
  render(<FeatureInspector projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi" choice={{kind:'urban',runId:'SYNTHETIC-catalogue',id:'SYNTHETIC-building'}} onGeometry={()=>{}} morphology />);
  expect(await screen.findByText(/Unknown · HEIGHT_UNKNOWN_LEVELS_NOT_CONVERTED/)).toBeVisible();expect(screen.getByText('6 · no conversion to metres')).toBeVisible();expect(screen.getByText('SYNTHETIC-building')).toBeVisible();
  expect(fetcher.mock.calls[0][0].url).toContain('kind=building');
});

it('inspects a selected non-building context without inventing a building footprint or height', async () => {
  fetcher.mockImplementation(async r => new Response(JSON.stringify({items: new URL(r.url).searchParams.get('kind')==='building' ? [] : [{id:'SYNTHETIC-bus-stop',geometry:{type:'Point',coordinates:[54.4,24.4]},source_id:'SYNTHETIC:node:1'}],sourceSummary:{}}),{headers}));
  render(<FeatureInspector projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi" choice={{kind:'urban',runId:'SYNTHETIC-catalogue',id:'SYNTHETIC-bus-stop'}} onGeometry={()=>{}} morphology />);
  expect(await screen.findByText(/Selected mapped context object has no eligible building footprint/)).toBeVisible();expect(screen.queryByText('Source height')).toBeNull();expect(screen.getByText('SYNTHETIC-bus-stop')).toBeVisible();
});
