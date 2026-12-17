"""Opt-in real A01 processing acceptance; no independent scientific validation claim."""
import hashlib
import json
import os
import tempfile
import time
import unittest
import uuid
from pathlib import Path
import httpx
import jsonschema
try:
    import numpy as np
    from rasterio.io import MemoryFile
except ImportError:
    MemoryFile=None
from check_workspace import API,CONTRACT,token
from check_database import connect
from therma_runtime import storage_client

PROJECT='1bdc93b0-c696-5843-8a44-a30d7af9987b'
AOI='6862c7ae-8381-586d-9c82-f9b828eeca1c'

@unittest.skipUnless(os.environ.get('THERMA_REAL_LST')=='1','Requires exact approved REAL study and original scene')
class LSTAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=httpx.Client(timeout=30)
        cls.planner,_=token('planner');cls.outsider,_=token('outsider')
        with connect() as db:
            cls.thermal=str(db.execute("SELECT id FROM therma.acquired_asset WHERE project_id=%s AND provider='LANDSAT' AND asset_name='lwir11' AND item_id='LC09_L2SP_160043_20230924_02_T1'",(PROJECT,)).fetchone()[0])
    @classmethod
    def tearDownClass(cls):cls.client.close()
    def call(self,method,path,body=None,actor=None,key=None):
        headers={'Authorization':'Bearer '+(actor or self.planner)}
        if key:headers['Idempotency-Key']=key
        r=self.client.request(method,API+path,json=body,headers=headers);return r.status_code,r.json()
    def test_real_output_scope_units_qa_and_original_lineage(self):
        request={'projectId':PROJECT,'aoiVersionId':AOI,'provider':'LANDSAT_LST','thermalAssetId':self.thermal,'config':{}}
        self.assertEqual(self.call('POST','/analysis/lst/runs',request,actor=self.outsider,key=uuid.uuid4().hex)[0],404)
        for change in [{'config':{'gridMeters':30}},{'thermalAssetId':str(uuid.uuid4())},{'aoiVersionId':str(uuid.uuid4())}]:
            self.assertEqual(self.call('POST','/analysis/lst/runs',{**request,**change},key=uuid.uuid4().hex)[0],422)
        key='approved-real-lst-a01-v1'+os.environ.get('THERMA_LST_RUN_SUFFIX','')
        status,job=self.call('POST','/analysis/lst/runs',request,key=key);self.assertEqual(status,202,job)
        status,repeated=self.call('POST','/analysis/lst/runs',request,key=key);self.assertEqual(repeated['id'],job['id'])
        print(json.dumps({'jobId':job['id'],'runId':job['runId']}),flush=True)
        deadline=time.monotonic()+300
        while job['state'] in ['QUEUED','RUNNING','VALIDATING'] and time.monotonic()<deadline:
            time.sleep(2);_,job=self.call('GET',f"/jobs/{job['id']}")
        self.assertEqual(job['state'],'SUCCEEDED',job)
        status,manifest=self.call('GET',f"/runs/{job['runId']}/manifest");self.assertEqual(status,200)
        jsonschema.validate(manifest,{'$ref':'#/components/schemas/RunManifest','components':CONTRACT['components']})
        summary=manifest['result']['observations'][0]
        self.assertEqual(summary['measurement'],'LAND_SURFACE_TEMPERATURE');self.assertEqual(summary['unit'],'degree_Celsius')
        self.assertEqual(summary['reviewStatus'],'PENDING');self.assertEqual(summary['gridMeters'],100);self.assertGreater(summary['validCells'],0)
        self.assertEqual(len(manifest['inputs']),6);self.assertEqual(manifest['geometrySha256'],'49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124')
        storage=storage_client()
        for asset in manifest['result']['assets']:
            result=storage.get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{PROJECT}/acquired/{asset['sha256']}")
            with result['Body'] as source:raw=source.read(16*1024*1024)
            self.assertEqual(len(raw),asset['byteSize']);self.assertEqual(hashlib.sha256(raw).hexdigest(),asset['sha256'])
            self.assertEqual(asset['metadata']['geometrySha256'],manifest['geometrySha256'])
            if asset['asset']=='surface-temperature-c.tif' and MemoryFile is not None:
                with MemoryFile(raw) as memory, memory.open() as raster:
                    self.assertEqual(raster.crs.to_epsg(),32640);self.assertEqual(raster.res,(100,100));self.assertTrue(np.isnan(raster.nodata))
                    values=raster.read(1);self.assertEqual(np.isfinite(values).sum(),summary['validCells'])
                    self.assertEqual(raster.tags()['unit'],'degree_Celsius')
                    self.assertEqual(raster.tags()['source_sha256'],next(i['sha256'] for i in manifest['inputs'] if i['asset_name']=='lwir11'))
                    self.assertAlmostEqual(float(np.nanmin(values)),summary['minimumSurfaceTemperatureC'],places=5)
            if asset['asset']=='valid-land-fraction.tif':
                self.assertEqual(asset['metadata']['unit'],'1')
            if asset['asset']=='missing-reason.tif':
                self.assertEqual(asset['metadata']['unit'],'class')
            if asset['asset']=='grid-cells.json':
                cells=json.loads(raw);self.assertEqual(sum(c['surfaceTemperatureC'] is not None for c in cells),summary['validCells'])
                self.assertTrue(any(c['nullReason']=='MIXED_AOI_BOUNDARY' for c in cells))
                self.assertTrue(all(c['nullReason'] is not None for c in cells if c['surfaceTemperatureC'] is None))
        print(json.dumps(summary),flush=True)

if __name__=='__main__':unittest.main(verbosity=2)
