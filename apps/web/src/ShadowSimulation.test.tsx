/** Explicit SYNTHETIC software fixtures; not validated real shadow observations. */
import { act, render, renderHook, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { StudyProvider, useStudy } from './StudyContext';
import { ShadowSimulationPanel, useShadowSimulation, useShadowMap, shadowTime } from './ShadowSimulation';
import { initialLayers } from './gis';
vi.mock('./identity', () => ({ identity: { subject: 'SYNTHETIC-member' }, accessToken: async () => 'SYNTHETIC-token' }));
const headers = { 'Content-Type': 'application/json' };
const result = { status: 'PARTIAL', classification: 'MODELLED', support: 'PARTIAL', eligibleObjectCount: 1, excludedObjectCount: 2, unknownHeightCount: 1, modelledShadowIntersectionAreaM2: 20, modelledShadowAreaFraction: .2, requestedAreaM2:100,supportedAreaM2:100,modelledUnionedShadowAreaM2:20,buildingFootprintAreaM2:10,maximumShadowLengthM:15,solar:{azimuthDegrees:90,elevationDegrees:45,daylightAvailable:true,status:'AVAILABLE',library:'pvlib0.13.1'},simulation:{timeUtc:'2026-12-16T08:00:00Z'},shadowLayer:{type:'FeatureCollection',features:[]},buildingLayer:{type:'FeatureCollection',features:[]},limitations:['SYNTHETIC engineering fixture only'],source:{},exportAllowed:false };
const normal = async (r: Request) => new Response(JSON.stringify(r.url.includes('/study/snapshot') ? {thermal:[],vegetation:[],hotspots:[],catalogues:[{runId:'SYNTHETIC-catalogue'}]} : result), {headers});
const fetcher = vi.fn(normal);
beforeEach(() => { localStorage.clear();sessionStorage.clear();fetcher.mockClear();fetcher.mockImplementation(normal);vi.stubGlobal('fetch',fetcher); });
afterEach(() => { vi.unstubAllGlobals(); });
const wrapper = ({children}:{children:React.ReactNode}) => <StudyProvider projectId="SYNTHETIC-project" aoiVersionId="SYNTHETIC-aoi">{children}</StudyProvider>;
function Consumer() { const state=useShadowSimulation(true,null,null);return <ShadowSimulationPanel state={state} map={null} choose={()=>{}} />; }

it('shows partial modelled fraction, explicit timezone and unknown occluders separately from observation time',async()=>{
 render(<Consumer />,{wrapper});await screen.findByRole('heading',{name:'Geographic shadow summary'});expect(screen.getByText('20% of AOI-supported requested area')).toBeVisible();
 expect(screen.getByText(/1 eligible shadow-casting objects · 2 excluded records · 1 polygon heights unknown/)).toBeVisible();
 expect(screen.getByText(/Simulation time is independent of the LST observation timeline/)).toBeVisible();expect(screen.getByLabelText('Simulation timezone')).toHaveValue('Asia/Dubai');
 expect(screen.getByText(/areas outside it are UNKNOWN/)).toBeVisible();
 const req=fetcher.mock.calls.find(([r])=>r.url.endsWith('/gis/shadows'))![0];expect(await req.clone().json()).toMatchObject({purpose:'RESEARCH',timezone:'Asia/Dubai',localTime:'12:00'});
});
it('coalesces rapid time changes into the final quarter-hour request',async()=>{
 const {result:r}=renderHook(()=>useShadowSimulation(true,null,null),{wrapper});await waitFor(()=>expect(r.current.data).not.toBeNull());fetcher.mockClear();
 act(()=>{r.current.setMinutes(540);r.current.setMinutes(555);r.current.setMinutes(570);});expect(r.current.data).toBeNull();
 await waitFor(()=>expect(r.current.data).not.toBeNull());const calls=fetcher.mock.calls.filter(([q])=>q.url.endsWith('/gis/shadows'));expect(calls).toHaveLength(1);expect((await calls[0][0].clone().json()).localTime).toBe('09:30');
 expect(shadowTime(1425)).toBe('23:45');
});
it('aborts obsolete responses and never presents late geometry as current',async()=>{
 let obsolete:Request|undefined,resolve:((r:Response)=>void)|undefined;
 fetcher.mockImplementation(async r=>{if(r.url.endsWith('/gis/shadows')&&!obsolete){obsolete=r;return new Promise<Response>(done=>{resolve=done;});}return normal(r);});
 const {result:r}=renderHook(()=>useShadowSimulation(true,null,null),{wrapper});await waitFor(()=>expect(obsolete).toBeDefined());
 act(()=>r.current.setMinutes(900));expect(r.current.data).toBeNull();expect(obsolete!.signal.aborted).toBe(true);await waitFor(()=>expect(r.current.data).not.toBeNull());
 await act(async()=>resolve!(new Response(JSON.stringify({...result,eligibleObjectCount:9999}),{headers})));expect(r.current.data?.eligibleObjectCount).toBe(1);
});
it('keeps polygon selection unavailable rather than substituting the AOI',async()=>{
 const {result:r}=renderHook(()=>useShadowSimulation(true,null,null),{wrapper});await waitFor(()=>expect(r.current.data).not.toBeNull());const before=fetcher.mock.calls.length;
 act(()=>r.current.setSupport('polygon'));expect(r.current.data).toBeNull();expect(r.current.error).toContain('Draw or enter an analysis polygon');expect(fetcher.mock.calls.length).toBe(before);
});
it('clears current results and stops playback on workspace exit',async()=>{
 const {result:r,rerender}=renderHook(({enabled})=>useShadowSimulation(enabled,null,null),{wrapper,initialProps:{enabled:true}});await waitFor(()=>expect(r.current.data).not.toBeNull());
 act(()=>r.current.setPlaying(true));expect(r.current.playing).toBe(true);rerender({enabled:false});expect(r.current.data).toBeNull();expect(r.current.playing).toBe(false);
});
it('playback waits for a completed result without queuing further requests',async()=>{
 let pending:Request|undefined;
 const {result:r,unmount}=renderHook(()=>useShadowSimulation(true,null,null),{wrapper});await waitFor(()=>expect(r.current.data).not.toBeNull());fetcher.mockClear();
 fetcher.mockImplementation(async req=>{if(req.url.endsWith('/gis/shadows')){pending=req;return new Promise<Response>(()=>{});}return normal(req);});
 act(()=>r.current.setPlaying(true));await waitFor(()=>expect(pending).toBeDefined(),{timeout:3000});await act(async()=>{await new Promise(done=>setTimeout(done,1700));});
 expect(fetcher.mock.calls.filter(([req])=>req.url.endsWith('/gis/shadows'))).toHaveLength(1);expect(r.current.minutes).toBe(735);unmount();expect(pending!.signal.aborted).toBe(true);
});
it('keeps nighttime projection unavailable with null fraction and no geometry',async()=>{
 fetcher.mockImplementation(async r=>r.url.includes('/study/snapshot')?normal(r):new Response(JSON.stringify({...result,status:'UNSUPPORTED',nullReason:'SUN_BELOW_HORIZON',modelledShadowAreaFraction:null,modelledShadowIntersectionAreaM2:null,solar:{...result.solar,daylightAvailable:false,status:'NIGHT'}}),{headers}));
 render(<Consumer />,{wrapper});await screen.findByText('Projection unsupported');expect(screen.getByText('Unavailable% of AOI-supported requested area')).toBeVisible();expect(screen.getByText(/SUN_BELOW_HORIZON/)).toBeVisible();
});
it('clears every projected layer when a new result is pending',()=>{
 const definitions=new Map(),sources=new Map<string,{setData:ReturnType<typeof vi.fn>}>();
 const map={getLayer:vi.fn((id:string)=>definitions.get(id)),getSource:vi.fn((id:string)=>sources.get(id)),addSource:vi.fn((id:string)=>sources.set(id,{setData:vi.fn()})),addLayer:vi.fn((l:{id:string})=>definitions.set(l.id,l)),moveLayer:vi.fn(),setLayoutProperty:vi.fn(),setPaintProperty:vi.fn()};
 const layers=initialLayers.map(l=>({...l,visible:l.id.startsWith('shadow-')}));
 const {rerender}=renderHook(({data})=>useShadowMap(map as never,data as never,layers,false),{initialProps:{data:result as typeof result|null}});
 expect(map.setLayoutProperty).toHaveBeenCalledWith('shadow-projected','visibility','visible');rerender({data:null});expect(map.setLayoutProperty).toHaveBeenCalledWith('shadow-projected','visibility','none');expect(sources.get('shadow-projected')!.setData).toHaveBeenLastCalledWith({type:'FeatureCollection',features:[]});
});

it('discards a late three-time pedestrian comparison after a simulation time change', async () => {
 const pedestrian = { mappedLengthM:100, supportedLengthM:80, modelledShadedLengthM:0, modelledShadedFraction:0, unresolvedLengthM:100 };
 let pending: Request | undefined;
 let resolve: ((response: Response) => void) | undefined;
 fetcher.mockImplementation(async req => {
  if (!req.url.endsWith('/gis/shadows')) return normal(req);
  const body = await req.clone().json();
  expect(body.pedestrianMode).toBe(true);
  if (body.comparePedestrian) {
   pending = req;
   return new Promise<Response>(done => { resolve = done; });
  }
  return new Response(JSON.stringify({ ...result, pedestrian }), { headers });
 });
 const { result: state } = renderHook(() => useShadowSimulation(true, null, null, true), { wrapper });
 await waitFor(() => expect(state.current.data?.pedestrian?.modelledShadedLengthM).toBe(0));
 act(() => state.current.compare());
 await waitFor(() => expect(pending).toBeDefined());
 act(() => state.current.setMinutes(900));
 expect(state.current.data).toBeNull();
 expect(pending!.signal.aborted).toBe(true);
 await waitFor(() => expect(state.current.data?.pedestrian).toBeDefined());
 await act(async () => resolve!(new Response(JSON.stringify({
  ...result, pedestrian: { ...pedestrian, comparison: [{ label:'Obsolete', modelledShadedLengthM:500 }] },
 }), { headers })));
 expect(state.current.data?.pedestrian?.comparison).toBeUndefined();
});

it('keeps the pedestrian facility receiver independent of shared segment inspection', async () => {
 const first = { kind:'urban' as const, runId:'SYNTHETIC-catalogue', id:'SYNTHETIC-school' };
 const second = { ...first, id:'SYNTHETIC-pedestrian-line' };
 const { result: state, rerender } = renderHook(({ choice }) => useShadowSimulation(true, choice, null, true), {
  wrapper, initialProps: { choice:first },
 });
 await waitFor(() => expect(state.current.data).not.toBeNull());
 act(() => state.current.selectFacility(first));
 await waitFor(() => expect(state.current.data).not.toBeNull());
 const requests = fetcher.mock.calls.filter(([request]) => request.url.endsWith('/gis/shadows'));
 expect(await requests.at(-1)![0].clone().json()).toMatchObject({
  objectId:first.id, bufferMeters:100, pedestrianMode:true,
 });
 rerender({ choice:second });
 expect(state.current.data).not.toBeNull();
 expect(state.current.facilityChoice).toEqual(first);
});
