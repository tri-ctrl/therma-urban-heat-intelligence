"""Opt-in display-only COG preparation of retained successful thermal grids. No acquisition/science rerun."""
import json,os,time
from pathlib import Path
import httpx
from check_workspace import API,token
from check_database import connect
from check_spatial_context import PROJECT,AOI,HOTSPOT
if os.environ.get('THERMA_PREPARE_GIS_DISPLAYS')!='1':raise SystemExit('Display preparation requires explicit opt-in')
jwt,_=token('planner')
with connect() as db:
    snapshots=db.execute('SELECT input_manifest->\'sources\' FROM control.analysis_run WHERE id=%s AND project_id=%s AND aoi_version_id=%s',(HOTSPOT,PROJECT,AOI)).fetchone()[0]
    rows=db.execute("SELECT m.manifest->>'sourceRunId' FROM control.run_artifact m JOIN control.analysis_run r ON r.id=m.run_id WHERE r.project_id=%s AND r.aoi_version_id=%s AND r.algorithm_id='COG_PREPARE'",(PROJECT,AOI)).fetchall()
published={row[0] for row in rows};results=[]
with httpx.Client(timeout=30,headers={'Authorization':'Bearer '+jwt}) as c:
    for source in snapshots:
        run=source['runId']
        if run in published:continue
        with connect() as db:
            date=db.execute("SELECT manifest->'result'->'observations'->0->>'sourceAcquiredAt' FROM control.run_artifact WHERE run_id=%s",(run,)).fetchone()[0]
            dates=db.execute("SELECT manifest->'result'->'summary'->>'sourceAcquiredAt' FROM control.run_artifact m JOIN control.analysis_run r ON r.id=m.run_id WHERE r.project_id=%s AND r.aoi_version_id=%s AND r.algorithm_id='COG_PREPARE'",(PROJECT,AOI)).fetchall()
        if date in {v[0] for v in dates}:continue
        response=c.post(API+'/analysis/tiles/runs',json={'projectId':PROJECT,'sourceRunId':run},headers={'Idempotency-Key':'gis-v3-display-'+run});response.raise_for_status();job=response.json()
        deadline=time.monotonic()+180
        while job['state'] in ['QUEUED','RUNNING','VALIDATING'] and time.monotonic()<deadline:
            time.sleep(1);r=c.get(API+'/jobs/'+job['id']);r.raise_for_status();job=r.json()
        if job['state']!='SUCCEEDED':raise SystemExit('Display preparation failed: '+json.dumps(job))
        manifest=c.get(API+'/runs/'+job['runId']+'/manifest');manifest.raise_for_status();m=manifest.json()
        assert m['sourceRunId']==run and m['result']['summary']['sourceAcquiredAt']==date
        assert all(a['metadata']['cog']['sourcePixelsUnchanged'] for a in m['result']['assets'])
        item={'runId':job['runId'],'jobId':job['id'],'sourceRunId':run,'date':date,'sourcePixelsUnchanged':True};results.append(item);print(json.dumps(item),flush=True)
print(json.dumps({'preparedDisplays':results,'scope':'Only display preparation of existing retained grids. No source acquisition, scientific computation/review or original overwrite.'}),flush=True)
