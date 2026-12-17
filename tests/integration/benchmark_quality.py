"""Opt-in, read-only retained-study latency samples; no ingestion or scientific execution."""
import concurrent.futures
import json
import math
import os
import statistics
import time
from io import BytesIO
import httpx
from PIL import Image
from check_workspace import API, token
from check_database import connect
from check_spatial_context import PROJECT, AOI, HOTSPOT, CATALOGUE
from check_heat_profile import LST, VEGETATION

if os.environ.get('THERMA_REAL_BENCHMARK')!='1':raise SystemExit('Set THERMA_REAL_BENCHMARK=1 for retained-study read-only measurement')

with connect() as db:
    component=db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()[0]
planner,_=token('planner');outsider,_=token('outsider')
q=dict(projectId=PROJECT,aoiVersionId=AOI,hotspotRunId=HOTSPOT,catalogueRunId=CATALOGUE,componentId=component,bufferMeters=500)
profile={**q,'lstRunId':LST,'vegetationRunId':VEGETATION}
z=14;x=int((54.405+180)/360*2**z);y=int((1-math.asinh(math.tan(math.radians(24.49)))/math.pi)/2*2**z)
paths={'inspection':('/heat-profiles',profile),'context':('/spatial-context',q),'tile':(f'/tiles/raster/{z}/{x}/{y}',dict(projectId=PROJECT,runId=LST))}
result={'scope':'Retained Al Reem local research stack, warm reads;10sequential samples per path;15mixed requests/3users', 'samples':{},'targetsSeconds':{'inspection':1,'context':2,'tile':.5}}
with httpx.Client(timeout=30,headers={'Authorization':'Bearer '+planner}) as c:
    for name,(path,params) in paths.items():
        warm=c.get(API+path,params=params);assert warm.status_code==200,(name,warm.status_code)
        if name=='tile':assert Image.open(BytesIO(warm.content)).convert('RGBA').getchannel('A').getextrema()[1]>0
        times=[]
        for _ in range(10):
            start=time.perf_counter();r=c.get(API+path,params=params);times.append(time.perf_counter()-start);assert r.status_code==200,(name,r.status_code)
        result['samples'][name]={'seconds':times,'p50':statistics.median(times),'p95':sorted(times)[math.ceil(.95*len(times))-1]}
    work=[('/heat-profiles',profile),('/spatial-context',q),('/heat-diagnoses',profile),('/exposure-summaries',profile),('/hotspots/'+component+'/recommendations',{k:v for k,v in profile.items() if k!='componentId'})]*3
    def fetch(item):
        start=time.perf_counter();r=c.get(API+item[0],params=item[1]);return {'status':r.status_code,'seconds':time.perf_counter()-start}
    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as pool:result['concurrent']=list(pool.map(fetch,work))
    assert all(row['status']==200 for row in result['concurrent']),result['concurrent']
    privacy=c.get(API+'/spatial-context',params=q,headers={'Authorization':'Bearer '+outsider});assert privacy.status_code==404
    result['cachedScopeIsolation']='PASS'
result['sampleTargetsMet']={name:row['p95']<=result['targetsSeconds'][name] for name,row in result['samples'].items()}
assert all(result['sampleTargetsMet'].values()),result['sampleTargetsMet']
print(json.dumps(result,sort_keys=True))
