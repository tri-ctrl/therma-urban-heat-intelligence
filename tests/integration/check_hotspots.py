"""Opt-in A02 acceptance using retained real grids; never acquire or rerun A01."""
import hashlib
import json
import os
import time
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
import httpx
import jsonschema
import psycopg
from check_workspace import API, CONTRACT, token
from check_database import connect
from check_jobs import internal
from therma_runtime import storage_client

PROJECT='1bdc93b0-c696-5843-8a44-a30d7af9987b'
AOI='6862c7ae-8381-586d-9c82-f9b828eeca1c'
RUNS=['edf800ef-1fb8-4516-baee-2f45fef64343','7203fb8f-b628-4fb0-986a-cfbc98526e46','93f3ea01-577b-4ab3-975d-b3150747b87d','9836d974-b509-416b-9579-f079f9864cec','6fadf204-63ad-4a37-bb4b-9b21a1456e8b']
KEY='approved-hotspots-a02-v1'
REQUEST={'projectId':PROJECT,'aoiVersionId':AOI,'sourceRunIds':RUNS,'referenceKind':'URBAN_RELATIVE'}

def preserved():
    with connect() as db:
        return db.execute("SELECT run_id,ordinal,cell_id,value,null_reason,valid_fraction FROM therma.tile_cell WHERE run_id IN ('9a3eb735-150b-4eeb-b19a-a2949d63266b','3108ed3c-64b2-44ed-9ba6-ba0f1b7f70de') ORDER BY run_id,ordinal").fetchall()

def schema(value,name):jsonschema.validate(value,{'$ref':'#/components/schemas/'+name,'components':CONTRACT['components']})

class HotspotPrivacy(unittest.TestCase):
    def test_anonymous_requests_are_denied(self):
        with httpx.Client(timeout=15) as c:
            for path in ['/hotspots','/hotspots/layers','/hotspots/cells']:self.assertEqual(c.get(API+path).status_code,401)
            self.assertEqual(c.post(API+'/analysis/hotspots/runs',json={}).status_code,401)

@unittest.skipUnless(os.environ.get('THERMA_REAL_HOTSPOTS')=='1' and os.environ.get('THERMA_HOTSPOT_MANUAL')=='1','Manual real retry acceptance requires idle consumer stopped')
class HotspotManual(unittest.TestCase):
    def test_fenced_failed_publication_then_recoverable_retry(self):
        planner,_=token('planner');before=preserved()
        with httpx.Client(timeout=75,headers={'Authorization':'Bearer '+planner}) as c:
            r=c.post(API+'/analysis/hotspots/runs',json=REQUEST,headers={'Idempotency-Key':KEY});self.assertEqual(r.status_code,202,r.text);job=r.json()
            self.assertEqual(job['state'],'QUEUED',job)
            code,claim=internal('/claim',{'workerId':'a02-manual-acceptance'});self.assertEqual(code,200,claim);self.assertEqual(claim['job']['id'],job['id'])
            def update(action,**fields):return internal('/'+job['id']+'/'+action,{'leaseToken':claim['leaseToken'],**fields})
            self.assertEqual(update('publish')[0],409)
            self.assertEqual(update('heartbeat',progress=90,phase='VALIDATING')[0],200)
            self.assertEqual(update('publish')[0],503)
            key=f"projects/{PROJECT}/runs/{job['runId']}/attempts/{claim['leaseToken']}/manifest.json"
            storage_client().put_object(Bucket=os.environ['S3_BUCKET'],Key=key,Body=b'{}')
            self.assertEqual(update('publish')[0],503)
            self.assertEqual(c.get(API+'/runs/'+job['runId']+'/manifest').status_code,409)
            self.assertEqual(c.get(API+'/hotspots/cells',params={'projectId':PROJECT,'runId':job['runId']}).status_code,404)
            with connect() as db:
                for table in ['hotspot_cell','hotspot_component']:
                    self.assertEqual(db.execute('SELECT count(*) FROM therma.'+table+' WHERE run_id=%s',(job['runId'],)).fetchone()[0],0)
                self.assertEqual(db.execute('SELECT count(*) FROM control.run_artifact WHERE run_id=%s',(job['runId'],)).fetchone()[0],0)
            code,failed=update('fail',errorCode='STORAGE_UNAVAILABLE',transientFailure=True);self.assertEqual(code,200,failed);self.assertEqual(failed['state'],'QUEUED')
            self.assertEqual(update('publish')[0],409)
            print(json.dumps({'manualRetryJobId':job['id'],'runId':job['runId'],'failedAttempt':claim['job']['attempt']}),flush=True)
        self.assertEqual(before,preserved())

@unittest.skipUnless(os.environ.get('THERMA_REAL_HOTSPOTS')=='1' and os.environ.get('THERMA_HOTSPOT_MANUAL')!='1','Requires approved real source runs and running worker')
class HotspotReal(unittest.TestCase):
    def test_spatial_database_rollback_after_cells_and_late_component_failure(self):
        # All writes are in a rollback-only fixture transaction; no source row is modified.
        marker=uuid.uuid4()
        with connect() as db:
            source=db.execute("SELECT r.id FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id WHERE r.project_id=%s AND r.algorithm_id='HOTSPOT_PERSISTENCE' AND j.state='SUCCEEDED' LIMIT 1",(PROJECT,)).fetchone()
            self.assertIsNotNone(source)
            with self.assertRaises(psycopg.errors.CheckViolation):
                with db.transaction():
                    db.execute("INSERT INTO control.analysis_run(id,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest) SELECT %s,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest FROM control.analysis_run WHERE id=%s",(marker,source[0]))
                    db.execute("INSERT INTO therma.hotspot_cell SELECT project_id,%s,ordinal,cell_id,valid_observations,valid_dates,median_anomaly_k,anomaly_iqr_k,persistence,null_reason,interval95,area_m2,geom FROM therma.hotspot_cell WHERE run_id=%s",(marker,source[0]))
                    self.assertEqual(db.execute('SELECT count(*) FROM therma.hotspot_cell WHERE run_id=%s',(marker,)).fetchone()[0],1055)
                    # A late component constraint failure must roll back every preceding cell.
                    db.execute("INSERT INTO therma.hotspot_component SELECT project_id,%s,component_id,cell_ids,0,geom FROM therma.hotspot_component WHERE run_id=%s",(marker,source[0]))
            self.assertEqual(db.execute('SELECT count(*) FROM therma.hotspot_cell WHERE run_id=%s',(marker,)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM control.analysis_run WHERE id=%s',(marker,)).fetchone()[0],0)
            db.rollback()

    def test_real_retry_idempotency_spatial_publication_api_and_preservation(self):
        planner,_=token('planner');outsider,_=token('outsider');before=preserved()
        self.assertEqual(len(before),2110)
        with httpx.Client(timeout=75,headers={'Authorization':'Bearer '+planner}) as c:
            for change in [{'referenceKind':'APPROVED_MATCHED'},{'sourceRunIds':[RUNS[0]]*5},{'sourceRunIds':[str(uuid.uuid4())]},{'aoiVersionId':str(uuid.uuid4())},{'thresholdK':1}]:
                r=c.post(API+'/analysis/hotspots/runs',json={**REQUEST,**change},headers={'Idempotency-Key':uuid.uuid4().hex});self.assertIn(r.status_code,[400,422],r.text)
            def submit(ids):return c.post(API+'/analysis/hotspots/runs',json={**REQUEST,'sourceRunIds':ids},headers={'Idempotency-Key':KEY})
            with ThreadPoolExecutor(max_workers=2) as pool:responses=list(pool.map(submit,[RUNS,list(reversed(RUNS))]))
            for r in responses:self.assertEqual(r.status_code,202,r.text)
            job=responses[0].json();self.assertEqual(job['id'],responses[1].json()['id'])
            r=c.post(API+'/analysis/hotspots/runs',json={**REQUEST,'sourceRunIds':RUNS[:1]},headers={'Idempotency-Key':KEY});self.assertEqual(r.status_code,409)
            deadline=time.monotonic()+180
            while job['state'] in ['QUEUED','RUNNING','VALIDATING'] and time.monotonic()<deadline:
                time.sleep(1);job=c.get(API+'/jobs/'+job['id']).json()
            self.assertEqual(job['state'],'SUCCEEDED',job);run=job['runId']
            if os.environ.get('THERMA_EXPECT_HOTSPOT_RETRY')=='1':self.assertEqual(job['attempt'],2)
            manifest=c.get(API+'/runs/'+run+'/manifest').json();schema(manifest,'RunManifest')
            summary=manifest['result']['summary'];self.assertEqual(summary['uniqueObservations'],5);self.assertEqual(summary['cellsWithPersistence'],708)
            self.assertEqual(summary['componentCount'],3);self.assertEqual(summary['componentCells'],13)
            self.assertAlmostEqual(summary['validPersistenceAreaFraction'],.7920926791133243)
            self.assertFalse(summary['operationalUse']);self.assertEqual(summary['weatherComparability'],'NOT_ESTABLISHED');self.assertEqual(summary['reviewStatus'],'PENDING');self.assertEqual(summary['independentValidation'],'NOT_PERFORMED')
            self.assertEqual(set(summary['sourceRunIds']),set(RUNS))
            r=c.get(API+'/hotspots/layers',params={'projectId':PROJECT,'aoiVersionId':AOI});self.assertEqual(r.status_code,200);schema(r.json(),'HotspotLayerPage');self.assertIn(run,[l['runId'] for l in r.json()['items']])
            cells=[];cursor=0
            while cursor is not None:
                r=c.get(API+'/hotspots/cells',params={'projectId':PROJECT,'runId':run,'cursor':cursor,'limit':100});self.assertEqual(r.status_code,200,r.text);page=r.json();schema(page,'HotspotCellPage');cells+=page['items'];cursor=page['nextCursor']
            self.assertEqual(len(cells),1055);self.assertEqual(sum(x['persistence'] is not None for x in cells),708)
            self.assertTrue(all(x['valid_observations']==5 and x['valid_dates']==5 for x in cells if x['persistence'] is not None))
            self.assertTrue(all((x['persistence'] is None)==(x['null_reason'] is not None) for x in cells));self.assertTrue(any(x['median_anomaly_k']<0 for x in cells if x['median_anomaly_k'] is not None))
            components=[];cursor=''
            while cursor is not None:
                r=c.get(API+'/hotspots',params={'projectId':PROJECT,'runId':run,'cursor':cursor,'limit':1});self.assertEqual(r.status_code,200,r.text);page=r.json();schema(page,'HotspotComponentPage');components+=page['items'];cursor=page['nextCursor']
            self.assertEqual(len(components),3);self.assertEqual(sum(len(x['cell_ids']) for x in components),13)
            with connect() as db:
                valid=db.execute('SELECT bool_and(ST_IsValid(geom)),sum(ST_Area(geom)),sum(area_m2) FROM therma.hotspot_component WHERE run_id=%s',(run,)).fetchone();self.assertEqual(valid,(True,130000.,130000.))
                self.assertEqual(db.execute('SELECT count(*) FROM control.run_artifact WHERE run_id=%s',(run,)).fetchone()[0],1)
            for path in ['/hotspots','/hotspots/cells','/hotspots/layers']:
                params={'projectId':PROJECT,'runId':run,'aoiVersionId':AOI};r=c.get(API+path,params=params,headers={'Authorization':'Bearer '+outsider});self.assertEqual(r.status_code,404)
            self.assertEqual(c.get(API+'/hotspots/cells',params={'projectId':PROJECT,'runId':str(uuid.uuid4())}).status_code,404)
            asset=manifest['result']['assets'][0];raw=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{PROJECT}/acquired/{asset['sha256']}")['Body'].read()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),asset['sha256']);report=json.loads(raw)
            for a,b in zip(cells,report['cells']):self.assertEqual([a['ordinal'],a['cell_id'],a['valid_observations'],a['valid_dates'],a['median_anomaly_k'],a['anomaly_iqr_k'],a['persistence'],a['null_reason'],a['interval95'],a['area_m2']],b)
            print(json.dumps({'jobId':job['id'],'runId':run,'attempt':job['attempt'],'artifactSha256':asset['sha256'],'summary':summary}),flush=True)
        self.assertEqual(before,preserved())

if __name__=='__main__':unittest.main(verbosity=2)
