"""Opt-in actual public-provider acceptance against the exact approved REAL study.

No synthetic scenes or scientific approvals are generated. All observations and
original private objects remain available after these tests.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import unittest
import uuid
import httpx
import jsonschema
from check_workspace import API, AUTH, CONTRACT, token
from check_database import connect
from therma_runtime import storage_client

PROJECT='1bdc93b0-c696-5843-8a44-a30d7af9987b'
AOI='6862c7ae-8381-586d-9c82-f9b828eeca1c'
GEOMETRY='49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124'
PROVIDERS=os.environ.get('THERMA_ACQUISITION_PROVIDERS','LANDSAT,SENTINEL2,OSM').split(',')

@unittest.skipUnless(os.environ.get('THERMA_REAL_ACQUISITION')=='1','Actual acquisition requires explicitly approved local study')
class RealAcquisitionAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=httpx.Client(timeout=30,follow_redirects=False)
        cls.planner, subject=token('planner')
        cls.outsider,_=token('outsider')
        with connect() as db:
            row=db.execute("SELECT s.geometry_sha256,s.study,p.data_mode,ST_OrderingEquals(v.geom,proposal.geom) FROM therma.study_approval s JOIN control.aoi_version v ON v.id=s.aoi_version_id JOIN control.project p ON p.id=v.project_id JOIN therma.aoi_proposal proposal ON proposal.proposal_key=s.proposal_key AND proposal.version=s.proposal_version WHERE v.id=%s AND p.id=%s",(AOI,PROJECT)).fetchone()
            if not row or row[0]!=GEOMETRY or row[2:]!=('REAL',True):
                raise RuntimeError('Exact approved REAL AOI is absent or differs')
            db.execute("INSERT INTO control.project_member(project_id,subject,role) VALUES (%s,%s,'admin') ON CONFLICT DO NOTHING",(PROJECT,subject))

    @classmethod
    def tearDownClass(cls): cls.client.close()

    def call(self,method,path,body=None,actor=None,key=None):
        headers={'Authorization':'Bearer '+(actor or self.planner)}
        if key: headers['Idempotency-Key']=key
        response=self.client.request(method,API+path,json=body,headers=headers)
        return response.status_code,response.json()

    def request(self,provider):
        request = {'projectId':PROJECT,'aoiVersionId':AOI,'provider':provider,'config':{'startDate':'2023-09-20','endDate':'2023-09-30','maxScenes':1,'maxPages':1,'maxCloudPercent':20}}
        if provider == 'SENTINEL2' and os.environ.get('THERMA_SENTINEL_MATCHED') == '1':
            request['config'].update(referenceDatetime='2023-09-24T06:46:36.654178Z', sentinelMatchDays=15)
        return request

    def test_01_scope_idempotency_and_cancellation(self):
        request=self.request('LANDSAT')
        self.assertEqual(self.call('POST','/ingestion/runs',request,actor=self.outsider,key=uuid.uuid4().hex)[0],404)
        for change in [{'aoiVersionId':str(uuid.uuid4())},{'config':{'startDate':'2022-01-01'}},{'config':{'gridMeters':30}},{'config':{'maxScenes':False}}]:
            self.assertEqual(self.call('POST','/ingestion/runs',{**request,**change},key=uuid.uuid4().hex)[0],422)
        key=uuid.uuid4().hex
        status,job=self.call('POST','/ingestion/runs',request,key=key);self.assertEqual(status,202,job)
        status,repeated=self.call('POST','/ingestion/runs',request,key=key);self.assertEqual(status,202);self.assertEqual(job['id'],repeated['id'])
        self.assertEqual(self.call('POST','/ingestion/runs',{**request,'provider':'OSM'},key=key)[0],409)
        status,cancelled=self.call('POST',f"/jobs/{job['id']}/cancel",{});self.assertEqual(status,200);self.assertEqual(cancelled['state'],'CANCELLED')
        self.assertEqual(self.call('GET',f"/jobs/{job['id']}",actor=self.outsider)[0],404)
        self.assertEqual(self.call('GET','/ingestion/assets?projectId='+PROJECT,actor=self.outsider)[0],404)

    def test_02_real_originals_qa_and_manifest(self):
        for provider in PROVIDERS:
            with self.subTest(provider=provider):
                # Stable keys allow a stopped acceptance run to resume without duplicate jobs.
                key='approved-real-v1-20230920-20230930-'+provider.lower()+os.environ.get('THERMA_ACQUISITION_RUN_SUFFIX','')
                status,job=self.call('POST','/ingestion/runs',self.request(provider),key=key)
                self.assertEqual(status,202,job)
                print(json.dumps({'provider':provider,'jobId':job['id'],'runId':job['runId']}),flush=True)
                deadline=time.monotonic()+1800
                previous=None
                while job['state'] in ['QUEUED','RUNNING','VALIDATING'] and time.monotonic()<deadline:
                    if (job['state'],job['progress'],job['attempt'])!=previous:
                        previous=(job['state'],job['progress'],job['attempt'])
                        print(provider,*previous,flush=True)
                    time.sleep(2)
                    _,job=self.call('GET',f"/jobs/{job['id']}")
                self.assertEqual(job['state'],'SUCCEEDED',job)
                status,manifest=self.call('GET',f"/runs/{job['runId']}/manifest")
                self.assertEqual(status,200,manifest)
                jsonschema.validate(manifest,{'$ref':'#/components/schemas/RunManifest','components':CONTRACT['components']})
                self.assertEqual(manifest['geometrySha256'],GEOMETRY)
                self.assertEqual(manifest['dataMode'],'REAL');self.assertEqual(manifest['reviewStatus'],'PENDING')
                self.assertEqual(manifest['result']['status'],'READY',manifest['result'].get('observations'))
                self.assertNotIn('sig=',json.dumps(manifest))
                storage=storage_client()
                for asset in manifest['result']['assets']:
                    result=storage.get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{PROJECT}/acquired/{asset['sha256']}")
                    digest=hashlib.sha256();size=0
                    with result['Body'] as stream:
                        while chunk:=stream.read(1024*1024): size+=len(chunk);digest.update(chunk)
                    self.assertEqual(size,asset['byteSize']);self.assertEqual(digest.hexdigest(),asset['sha256'])
                    if provider == 'SENTINEL2' and asset['asset'] == 'red':
                        self.assertIn('Copernicus', asset['metadata']['license'])
                        self.assertIn('licenseUrl', asset['metadata'])
                    if provider == 'OSM' and asset['asset'] in ['osm.json','context.geojson']:
                        self.assertEqual(asset['metadata']['license'],'ODbL-1.0')
                        self.assertGreater(asset['metadata']['featureCount'],0)
                        self.assertFalse(asset['metadata']['historicalAlignment'])
                        obj=storage.get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{PROJECT}/acquired/{asset['sha256']}")
                        with obj['Body'] as source: raw=json.loads(source.read(16*1024*1024+1))
                        if asset['asset'] == 'osm.json':
                            self.assertTrue(any(e.get('type')=='way' and len(e.get('geometry',[]))>=2 for e in raw['elements']))
                        else:
                            self.assertTrue(any(e.get('geometry',{}).get('type') in ['LineString','Polygon','MultiPolygon'] for e in raw['features']))
                if provider!='OSM':
                    for observation in manifest['result']['observations']:
                        if provider == 'SENTINEL2' and os.environ.get('THERMA_SENTINEL_MATCHED') == '1':
                            from datetime import datetime
                            observed=datetime.fromisoformat(observation['datetime'].replace('Z','+00:00'))
                            reference=datetime.fromisoformat(self.request(provider)['config']['referenceDatetime'].replace('Z','+00:00'))
                            self.assertLessEqual(abs((observed-reference).total_seconds()),15*86400)
                        qa=observation['coverage']
                        self.assertEqual(qa['aoiPixels'],qa['validLandPixels']+qa['waterPixels']+qa['invalidPixels'])
                        self.assertGreaterEqual(qa['validFractionOfAoi'],.7)
                print(json.dumps({'provider':provider,'assets':len(manifest['result']['assets']),'observations':manifest['result']['observations'],'bytes':sum(a['byteSize'] for a in manifest['result']['assets'])}),flush=True)

if __name__=='__main__': unittest.main(verbosity=2)
