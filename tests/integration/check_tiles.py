"""Real tile serving acceptance; no scientific validation or synthetic fallback."""
import hashlib
import json
import math
import os
import time
import unittest
import uuid
from io import BytesIO
import httpx
import jsonschema
from check_workspace import API,CONTRACT,token
from check_database import connect
from therma_runtime import storage_client

PROJECT='1bdc93b0-c696-5843-8a44-a30d7af9987b'
AOI='6862c7ae-8381-586d-9c82-f9b828eeca1c'
SOURCE='6fadf204-63ad-4a37-bb4b-9b21a1456e8b'

class TilePrivacy(unittest.TestCase):
    def test_direct_service_and_public_api_require_identity(self):
        with httpx.Client(timeout=15) as client:
            query=f'?projectId={PROJECT}&runId={SOURCE}'
            for path in ['/tiles/raster/12/2666/1760','/tiles/vector/12/2666/1760','/tiles/layers'+f'?projectId={PROJECT}&aoiVersionId={AOI}']:
                response=client.get(API+path+(query if '?' not in path else ''))
                self.assertEqual(response.status_code,401)
            for path in ['/vector/0/0/0','/cog/tiles/WebMercatorQuad/0/0/0.png']:
                response=client.get('http://tile-server:8001'+path+query)
                self.assertEqual(response.status_code,403)
            response=client.get('http://tile-server:8001/cog/tiles/WebMercatorQuad/0/0/0.png?url=http://postgres')
            self.assertEqual(response.status_code,400)

@unittest.skipUnless(os.environ.get('THERMA_REAL_TILES')=='1','Requires existing approved REAL LST run; never ingest again')
class RealTiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=httpx.Client(timeout=40)
        cls.planner,_=token('planner');cls.outsider,_=token('outsider');cls.reviewer,_=token('reviewer')
    @classmethod
    def tearDownClass(cls):cls.client.close()
    def call(self,method,path,body=None,actor=None,key=None):
        headers={'Authorization':'Bearer '+(actor or self.planner)}
        if key:headers['Idempotency-Key']=key
        return self.client.request(method,API+path,json=body,headers=headers)
    def test_unchanged_cog_pixels_mvt_rbac_and_accessible_cells(self):
        from PIL import Image
        import mapbox_vector_tile
        request={'projectId':PROJECT,'sourceRunId':SOURCE}
        self.assertEqual(self.call('POST','/analysis/tiles/runs',request,actor=self.outsider,key=uuid.uuid4().hex).status_code,404)
        self.assertEqual(self.call('POST','/analysis/tiles/runs',{**request,'sourceRunId':str(uuid.uuid4())},key=uuid.uuid4().hex).status_code,404)
        response=self.call('POST','/analysis/tiles/runs',request,key='approved-lst-display-cog-v1'+os.environ.get('THERMA_TILES_RUN_SUFFIX',''));self.assertEqual(response.status_code,202,response.text)
        job=response.json()
        self.assertEqual(self.call('POST','/analysis/tiles/runs',request,key='approved-lst-display-cog-v1'+os.environ.get('THERMA_TILES_RUN_SUFFIX','')).json()['id'],job['id'])
        deadline=time.monotonic()+180
        while job['state'] in ['QUEUED','RUNNING','VALIDATING'] and time.monotonic()<deadline:
            time.sleep(2);job=self.call('GET','/jobs/'+job['id']).json()
        self.assertEqual(job['state'],'SUCCEEDED',job);run=job['runId']
        print(json.dumps({'tileRunId':run,'jobId':job['id'],'sourceRunId':SOURCE}),flush=True)
        manifest=self.call('GET',f'/runs/{run}/manifest').json()
        jsonschema.validate(manifest,{'$ref':'#/components/schemas/RunManifest','components':CONTRACT['components']})
        self.assertEqual(manifest['result']['summary']['validCells'],708)
        self.assertEqual(manifest['result']['summary']['aoiCells'],1055)
        for asset in manifest['result']['assets']:
            stored=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{PROJECT}/acquired/{asset['sha256']}",Range='bytes=0-127')
            self.assertEqual(stored['ResponseMetadata']['HTTPStatusCode'],206)
            self.assertEqual(len(stored['Body'].read()),128)
            self.assertTrue(asset['metadata']['cog']['structuralValidation']['valid'])
            self.assertTrue(asset['metadata']['cog']['sourcePixelsUnchanged'])
        layerResponse=self.call('GET',f'/tiles/layers?projectId={PROJECT}&aoiVersionId={AOI}');self.assertEqual(layerResponse.status_code,200)
        jsonschema.validate(layerResponse.json(),{'$ref':'#/components/schemas/TileLayerPage','components':CONTRACT['components']})
        cells=[];cursor=0
        while True:
            page=self.call('GET',f'/tiles/cells?projectId={PROJECT}&runId={run}&limit=100&cursor={cursor}').json();cells.extend(page['items'])
            if page['nextCursor'] is None:break
            cursor=page['nextCursor']
        self.assertEqual(len(cells),1055);self.assertEqual(sum(c['value'] is not None for c in cells),708)
        original=next(a for a in manifest['inputs'] if a['asset_name']=='grid-cells.json')
        raw=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{PROJECT}/acquired/{original['sha256']}")['Body'].read()
        original_cells=json.loads(raw)
        self.assertEqual([(c['cell_id'],c['value'],c['null_reason']) for c in cells],[(c['cellId'],c['surfaceTemperatureC'],c['nullReason']) for c in original_cells])
        z=14;x=int((54.405+180)/360*2**z);y=int((1-math.asinh(math.tan(math.radians(24.49)))/math.pi)/2*2**z)
        for kind in ['raster','vector']:
            path=f'/tiles/{kind}/{z}/{x}/{y}?projectId={PROJECT}&runId={run}'
            self.assertEqual(self.call('GET',path,actor=self.outsider).status_code,404)
            self.assertEqual(self.call('GET',path.replace(PROJECT,str(uuid.uuid4()))).status_code,404)
            response=self.call('GET',path);self.assertEqual(response.status_code,200,response.text[:100] if response.status_code!=200 else '')
            self.assertEqual(response.headers['cache-control'],'no-store');self.assertEqual(response.headers['vary'],'Authorization')
            if kind=='raster':
                self.assertEqual(response.headers['content-type'],'image/png')
                image=Image.open(BytesIO(response.content)).convert('RGBA');self.assertEqual(image.size,(256,256))
                self.assertTrue(any(p[3]>0 for p in image.getdata()));self.assertTrue(any(p[3]==0 for p in image.getdata()))
            else:
                tile=mapbox_vector_tile.decode(response.content);features=tile['lst_cells']['features'];self.assertGreater(len(features),0)
                self.assertEqual(len({f['id'] for f in features}),len(features))
                by_id={c['ordinal']:c for c in cells}
                for feature in features:
                    source=by_id[feature['id']];props=feature['properties'];self.assertEqual(props['cell_id'],source['cell_id'])
                    if source['value'] is None:
                        self.assertNotIn('surface_temperature_c',props);self.assertEqual(props['null_reason'],source['null_reason'])
                    else:self.assertAlmostEqual(props['surface_temperature_c'],source['value'],places=6)
        for kind in ['raster','vector']:
            for coords in ['19/0/0','1/2/0','1/0/-1']:
                self.assertEqual(self.call('GET',f'/tiles/{kind}/{coords}?projectId={PROJECT}&runId={run}').status_code,400)
            response=self.call('GET',f'/tiles/{kind}/0/0/0?projectId={PROJECT}&runId={run}');self.assertEqual(response.status_code,200,response.text[:150])
            empty=self.call('GET',f'/tiles/{kind}/14/0/0?projectId={PROJECT}&runId={run}');self.assertEqual(empty.status_code,200)
            if kind=='vector':self.assertEqual(mapbox_vector_tile.decode(empty.content),{})
            else:self.assertEqual(Image.open(BytesIO(empty.content)).convert('RGBA').getextrema()[3],(0,0))
        self.assertEqual(self.call('GET',f'/tiles/cells?projectId={PROJECT}&runId={run}&limit=101').status_code,400)
        self.assertEqual(self.call('GET',f'/tiles/cells?projectId={PROJECT}&runId={SOURCE}').status_code,404)
        with connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM therma.tile_cell WHERE run_id=%s AND value IS NOT NULL',(run,)).fetchone()[0],708)
        print('COG source/mask verification, PNG alpha, decoded PostGIS MVT, exact 708 accepted cells, private access and empty tiles passed.',flush=True)

if __name__=='__main__':unittest.main(verbosity=2)
