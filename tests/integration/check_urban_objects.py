"""Retained OSM acceptance. No provider download, source replacement or scientific validation."""
import hashlib
import json
import os
import time
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
import httpx
import psycopg
from shapely.geometry import shape
from check_workspace import API, token
from check_database import connect
from check_hotspots import preserved, schema
from therma_runtime import storage_client

PROJECT = '1bdc93b0-c696-5843-8a44-a30d7af9987b'
AOI = '6862c7ae-8381-586d-9c82-f9b828eeca1c'
ASSET = '28622cd1-77d3-4820-b5ce-9b0b2cc2abe8'
SOURCE_SHA = 'ef76f743c81fe3b6397efab2c2623569feb960e112ee64ddaf3b4bb752a62d18'
REQUEST = {'projectId': PROJECT, 'aoiVersionId': AOI, 'contextAssetId': ASSET}
KEY = 'approved-urban-objects-v1-canonical'

class ObjectPrivacy(unittest.TestCase):
    def test_anonymous_and_synthetic_project_rejection(self):
        with httpx.Client(timeout=20) as c:
            for path in ['/urban-objects', '/urban-objects/catalogues']:
                self.assertEqual(c.get(API+path).status_code, 401)
            self.assertEqual(c.post(API+'/analysis/urban-objects/runs', json={}).status_code, 401)
            planner, _ = token('planner'); outsider, _ = token('outsider')
            c.headers['Authorization'] = 'Bearer '+planner
            p = c.post(API+'/projects', json={'name': 'SYNTHETIC urban catalogue rejection fixture', 'dataMode': 'SYNTHETIC'}).json()['id']
            request = {**REQUEST, 'projectId': p}
            self.assertEqual(c.post(API+'/analysis/urban-objects/runs', json=request, headers={'Idempotency-Key': uuid.uuid4().hex}).status_code, 422)
            for path in ['/urban-objects', '/urban-objects/catalogues']:
                self.assertEqual(c.get(API+path, params={'projectId': p, 'runId': str(uuid.uuid4()), 'aoiVersionId': AOI}, headers={'Authorization': 'Bearer '+outsider}).status_code, 404)

@unittest.skipUnless(os.environ.get('THERMA_REAL_URBAN_OBJECTS') == '1', 'Requires retained approved OSM snapshot; no acquisition')
class ObjectsReal(unittest.TestCase):
    def test_real_catalogue_publication_identity_geometry_provenance_scope_and_preservation(self):
        before = preserved(); self.assertEqual(len(before), 2110)
        planner, _ = token('planner'); outsider, _ = token('outsider')
        with httpx.Client(timeout=75, headers={'Authorization': 'Bearer '+planner}) as c:
            for change in [{'contextAssetId': str(uuid.uuid4())}, {'contextAssetId': '41d4c118-711c-4785-bc49-b9fa43b302b6'}, {'aoiVersionId': str(uuid.uuid4())}, {'bufferMeters': 300}]:
                r = c.post(API+'/analysis/urban-objects/runs', json={**REQUEST, **change}, headers={'Idempotency-Key': uuid.uuid4().hex}); self.assertIn(r.status_code, [400,422], r.text)
            def submit(_): return c.post(API+'/analysis/urban-objects/runs', json=REQUEST, headers={'Idempotency-Key': KEY})
            with ThreadPoolExecutor(max_workers=2) as pool: responses = list(pool.map(submit, range(2)))
            for r in responses: self.assertEqual(r.status_code,202,r.text)
            job = responses[0].json(); self.assertEqual(job['id'], responses[1].json()['id'])
            self.assertEqual(c.post(API+'/analysis/urban-objects/runs', json={**REQUEST,'contextAssetId':str(uuid.uuid4())}, headers={'Idempotency-Key':KEY}).status_code,409)
            deadline = time.monotonic()+180
            while job['state'] in ['QUEUED','RUNNING','VALIDATING'] and time.monotonic()<deadline:
                time.sleep(1); job=c.get(API+'/jobs/'+job['id']).json()
            self.assertEqual(job['state'],'SUCCEEDED',job); run=job['runId']
            manifest=c.get(API+'/runs/'+run+'/manifest').json(); schema(manifest,'RunManifest')
            summary=manifest['result']['summary']; self.assertEqual(summary['sourceSha256'],SOURCE_SHA)
            self.assertEqual(summary['inputFeatureCount'],6337); self.assertFalse(summary['historicalAlignment']); self.assertEqual(summary['completeness'],'UNKNOWN')
            self.assertEqual(summary['reviewStatus'],'PENDING'); self.assertEqual(summary['independentValidation'],'NOT_PERFORMED')
            storage=storage_client(); bucket=os.environ['S3_BUCKET']
            def blob(asset):
                raw=storage.get_object(Bucket=bucket,Key=f"projects/{PROJECT}/acquired/{asset['sha256']}")['Body'].read(16777217)
                self.assertEqual(hashlib.sha256(raw).hexdigest(),asset['sha256']); return json.loads(raw)
            original=blob({'sha256':SOURCE_SHA}); output=blob(manifest['result']['assets'][0])
            aoi=shape(manifest['geometry'])
            # Independently select the original geometries; no weather/validation inference.
            selected={f"osm:{f['properties']['@type']}:{f['properties']['@id']}": f for f in original['features'] if shape(f['geometry']).is_valid and not shape(f['geometry']).is_empty and shape(f['geometry']).intersects(aoi)}
            self.assertEqual(len(selected),summary['objectCount']); self.assertEqual(output['summary'],summary)
            self.assertEqual(set(selected),{o['sourceId'] for o in output['objects']})
            r=c.get(API+'/urban-objects/catalogues',params={'projectId':PROJECT,'aoiVersionId':AOI}); self.assertEqual(r.status_code,200,r.text);schema(r.json(),'UrbanObjectCataloguePage')
            self.assertIn(run,[r['runId'] for r in r.json()['items']])
            objects=[]; cursor=''
            while cursor is not None:
                r=c.get(API+'/urban-objects',params={'projectId':PROJECT,'runId':run,'cursor':cursor,'limit':100}); self.assertEqual(r.status_code,200,r.text);page=r.json();schema(page,'UrbanObjectPage');objects+=page['items'];cursor=page['nextCursor']
            self.assertEqual(len(objects),len(selected));self.assertEqual(len({o['id'] for o in objects}),len(objects))
            stored={o['sourceId']:o for o in output['objects']}
            for o in objects:
                source=selected[o['sourceId']]; tags=source['properties']
                self.assertEqual(o['id'],str(uuid.uuid5(uuid.NAMESPACE_URL,f"https://www.openstreetmap.org/{tags['@type']}/{tags['@id']}")))
                self.assertEqual(o['tags'],tags);self.assertEqual(o['sourceVersion'],tags['@version']);self.assertEqual(o['categories'],stored[o['sourceId']]['categories'])
                self.assertTrue(shape(o['geometry']).equals_exact(shape(source['geometry']),1e-12));self.assertEqual(o['sourceSha256'],SOURCE_SHA);self.assertEqual(o['sourceAssetId'],ASSET)
                self.assertEqual(o['sourceRunId'],manifest['sourceRunId'])
            for category in summary['categoryCounts']:
                r=c.get(API+'/urban-objects',params={'projectId':PROJECT,'runId':run,'category':category,'limit':100}); self.assertEqual(r.status_code,200,r.text)
                self.assertTrue(all(category in o['categories'] for o in r.json()['items']))
                self.assertEqual(bool(r.json()['items']),bool(summary['categoryCounts'][category]))
            for path in ['/urban-objects','/urban-objects/catalogues']:
                self.assertEqual(c.get(API+path,params={'projectId':PROJECT,'runId':run,'aoiVersionId':AOI},headers={'Authorization':'Bearer '+outsider}).status_code,404)
            for changes in [{'cursor':'bad'},{'limit':101},{'category':'CANOPY'}]:
                self.assertEqual(c.get(API+'/urban-objects',params={'projectId':PROJECT,'runId':run,**changes}).status_code,400)
            self.assertEqual(c.get(API+'/urban-objects',params={'projectId':PROJECT,'runId':str(uuid.uuid4())}).status_code,404)
            with connect() as db:
                count,valid=db.execute('SELECT count(*),bool_and(ST_IsValid(geom)) FROM therma.urban_object WHERE run_id=%s',(run,)).fetchone();self.assertEqual(count,len(objects));self.assertTrue(valid)
                self.assertEqual(db.execute('SELECT count(*) FROM therma.urban_object o JOIN control.aoi_version a ON a.id=%s WHERE o.run_id=%s AND NOT ST_Intersects(o.geom,a.geom)',(AOI,run)).fetchone()[0],0)
            print(json.dumps({'jobId':job['id'],'runId':run,'attempt':job['attempt'],'outputSha256':manifest['result']['assets'][0]['sha256'],'outputBytes':manifest['result']['assets'][0]['byteSize'],'summary':summary}),flush=True)
        self.assertEqual(before,preserved())

    def test_z_late_constraint_failure_rolls_back_catalogue_batch(self):
        marker=uuid.uuid4()
        with connect() as db:
            source=db.execute("SELECT r.id FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id WHERE r.project_id=%s AND r.algorithm_id='URBAN_OBJECTS' AND j.state='SUCCEEDED' LIMIT 1",(PROJECT,)).fetchone();self.assertIsNotNone(source)
            with self.assertRaises(psycopg.errors.CheckViolation):
                with db.transaction():
                    db.execute('INSERT INTO control.analysis_run(id,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest) SELECT %s,project_id,aoi_version_id,algorithm_id,algorithm_version,input_manifest FROM control.analysis_run WHERE id=%s',(marker,source[0]))
                    db.execute('INSERT INTO therma.urban_object SELECT project_id,%s,id,source_id,source_version,source_updated_at,timestamp_null_reason,categories,tags,source_asset_id,source_run_id,source_sha256,geom FROM therma.urban_object WHERE run_id=%s',(marker,source[0]))
                    self.assertGreater(db.execute('SELECT count(*) FROM therma.urban_object WHERE run_id=%s',(marker,)).fetchone()[0],0)
                    db.execute("INSERT INTO therma.urban_object SELECT project_id,%s,%s,source_id||'bad',source_version,source_updated_at,timestamp_null_reason,categories,tags,source_asset_id,source_run_id,source_sha256,geom FROM therma.urban_object WHERE run_id=%s LIMIT 1",(marker,uuid.uuid4(),source[0]))
            self.assertEqual(db.execute('SELECT count(*) FROM therma.urban_object WHERE run_id=%s',(marker,)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM control.analysis_run WHERE id=%s',(marker,)).fetchone()[0],0)
            db.rollback()

if __name__=='__main__':unittest.main(verbosity=2)
