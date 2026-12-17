/** Explicit SYNTHETIC fixtures for engineering checks; never production data. */
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, afterEach, expect, it, vi } from 'vitest';
import { StudyProvider, useStudy } from './StudyContext';
import { VegetationPanel, useVegetation, useVegetationMap, formatVegetation } from './VegetationIntelligence';
import { initialLayers } from './gis';
vi.mock('./identity',()=>({identity:{subject:'SYNTHETIC-member'},accessToken:async()=> 'SYNTHETIC-token'}));
const metric={mean:0,minimum:0,maximum:0,validAreaM2:50,validCoverageFraction:.5,status:'PARTIAL',nullReason:null};
const empty={type:'FeatureCollection',features:[]};
const result={mapped:{mappedVegetationAreaM2:0,mappedVegetationRatio:0,vegetationPolygonCount:0,parkUnionAreaM2:0,parkRecordCount:0,parkAreaRatio:0,overlapRemovedAreaM2:0,canopyAreaM2:null,canopyCoverageRatio:null,vegetationHeightM:null,treeCount:null,actualVegetationCoverageRatio:null,actualVegetationNullReason:'INCOMPLETE_TAGGED_INVENTORY_NOT_OBSERVED_TOTAL_COVER',unsupportedReason:'NO_SUITABLE_TREE_CROWN_GEOMETRY_OR_HEIGHT_SOURCE'},lst:metric,ndvi:metric,lstOnMappedVegetation:metric,ndviOnMappedVegetation:metric,jointContext:{validAreaM2:0,validCoverageFraction:0,meanLstC:null,meanNdvi:null,nullReason:'NO_JOINT_ACCEPTED_CELL_SUPPORT'},historicalLandCover:{classes:[],validCoverageFraction:0,validClassifiedAreaM2:0,vegetationAreaEstimateM2:null,vegetationFractionOfClassifiedSupport:null,nullReason:'NO_ACCEPTED_CLASSIFIED_SUPPORT'},sources:{},requestedAreaM2:100,supportedAreaM2:50,aoiCoverageFraction:.5,status:'PARTIAL',vegetationLayer:empty,parkLayer:empty,screening:{candidateCount:0,evaluatedCount:0,unknownCount:5,features:empty,status:'UNAVAILABLE',nullReason:'NO_CELLS_WITH_ALL_REQUESTED_INDICATORS'},populationContext:null,populationContextNullReason:'MISSING_SOURCE',limitations:['SYNTHETIC test fixture only']};
const headers={'Content-Type':'application/json'};
const normal=async(r:Request)=>new Response(JSON.stringify(r.url.includes('/study/snapshot')?{thermal:[],vegetation:[],hotspots:[],catalogues:[{runId:'SYNTHETIC-catalogue'}]}:result),{headers});
const fetcher=vi.fn(normal);
beforeEach(()=>{localStorage.clear();fetcher.mockClear();fetcher.mockImplementation(normal);vi.stubGlobal('fetch',fetcher);});afterEach(()=>vi.unstubAllGlobals());
function Consumer(){const study=useStudy(),state=useVegetation(true,null,null,'SYNTHETIC-population');return <><button onClick={()=>study.select({catalogue:'SYNTHETIC-other'})}>Other catalogue</button><VegetationPanel state={state} map={null} choose={()=>{}} populationAvailable /></>;}
const mount=()=>render(<StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi"><Consumer /></StudyProvider>);
it('shows mapped zero with incomplete inventory while canopy and joint NoData remain unavailable',async()=>{
 mount();await screen.findByText('0 m² · 0 polygons');expect(screen.getByText('0% of AOI-supported area · inventory incomplete')).toBeVisible();expect(screen.getByText(/Tree inventory, canopy extent/)).toHaveTextContent('Unavailable');expect(screen.getByRole('region',{name:'Thermal vegetation context'})).toHaveTextContent('NO_JOINT_ACCEPTED_CELL_SUPPORT');expect(screen.getByText(/No vegetation extrusion is supported/)).toBeVisible();
});
it('clears obsolete source responses immediately and uses exact study references',async()=>{
 mount();await screen.findByText('0 m² · 0 polygons');let resolve!:(r:Response)=>void;fetcher.mockImplementation(r=>r.url.endsWith('/gis/vegetation')?new Promise(r=>{resolve=r;}):normal(r));
 await userEvent.click(screen.getByText('Other catalogue'));await waitFor(()=>expect(screen.queryByText('0 m² · 0 polygons')).not.toBeInTheDocument());const calls=fetcher.mock.calls.filter(([r])=>r.url.endsWith('/gis/vegetation'));const body=await calls.at(-1)![0].clone().json();expect(body.catalogueRunId).toBe('SYNTHETIC-other');expect(body.purpose).toBe('RESEARCH');await act(async()=>resolve(new Response(JSON.stringify(result),{headers})));
});
it('rejects unsupported polygon choice without fetching or substituting the AOI',async()=>{
 mount();await screen.findByText('0 m² · 0 polygons');const before=fetcher.mock.calls.filter(([r])=>r.url.endsWith('/gis/vegetation')).length;await userEvent.selectOptions(screen.getByLabelText('Vegetation analysis area'),'polygon');await screen.findByText(/Draw or enter a polygon/);expect(fetcher.mock.calls.filter(([r])=>r.url.endsWith('/gis/vegetation')).length).toBe(before);
});
it('submits explicit editable thresholds and reports unknown candidates without scoring',async()=>{
 mount();await screen.findByText('0 m² · 0 polygons');await userEvent.click(screen.getByText('Vegetation gap screening controls'));await userEvent.click(screen.getByLabelText('Enable descriptive vegetation gap screening'));await screen.findByText(/0 candidates · 0 evaluated · 5 UNKNOWN excluded/);const calls=fetcher.mock.calls.filter(([r])=>r.url.endsWith('/gis/vegetation'));expect((await calls.at(-1)![0].clone().json()).screening).toEqual({maximumMappedRatio:.1,maximumNdvi:.2,minimumLstC:42,minimumPopulation:null});expect(screen.getByText(/not approved planting locations or validated heat risk/)).toBeVisible();
});
it('reuses MapLibre data, visibility and opacity while clearing obsolete geometries',()=>{
 const sources:Record<string,{setData:ReturnType<typeof vi.fn>}>= {},layers:Record<string,unknown>={};const map={getSource:(id:string)=>sources[id],addSource:vi.fn((id:string)=>{sources[id]={setData:vi.fn()};}),getLayer:(id:string)=>layers[id],addLayer:vi.fn((l:{id:string})=>{layers[l.id]=l;}),setLayoutProperty:vi.fn(),setPaintProperty:vi.fn(),moveLayer:vi.fn()};
 function C({data}:{data:typeof result|null}){useVegetationMap(map as never,data as never,initialLayers.map(l=>l.id==='mapped-vegetation'?{...l,visible:true,opacity:.35}:l));return null;}
 const r=render(<C data={result}/>);expect(map.setLayoutProperty).toHaveBeenCalledWith('mapped-vegetation','visibility','visible');expect(map.setPaintProperty).toHaveBeenCalledWith('mapped-vegetation','fill-opacity',.35);expect(map.addLayer.mock.calls.some(([l])=>(l as {type?:string}).type==='fill-extrusion')).toBe(false);r.rerender(<C data={null}/>);expect(sources['mapped-vegetation'].setData).toHaveBeenLastCalledWith(empty);expect(map.setLayoutProperty).toHaveBeenLastCalledWith('vegetation-supported','visibility','none');
});

it('formats numerical roundoff as display zero while preserving unavailable and meaningful negatives',()=>{expect(formatVegetation(-1.8189894035458565e-12)).toBe('0');expect(formatVegetation(0)).toBe('0');expect(formatVegetation(null)).toBe('Unavailable');expect(formatVegetation(-.2)).toBe('-0.2');});
