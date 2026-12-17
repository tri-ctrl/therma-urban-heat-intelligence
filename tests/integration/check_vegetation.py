"""Opt-in real optical/historical context acceptance; no scientific validation claim."""
import json
import os
import time
import unittest
import uuid
from io import BytesIO
import httpx
import jsonschema
from PIL import Image
import mapbox_vector_tile
from check_workspace import API,CONTRACT,token
from check_database import connect

PROJECT='1bdc93b0-c696-5843-8a44-a30d7af9987b'
AOI='6862c7ae-8381-586d-9c82-f9b828eeca1c'

class VegetationPrivacy(unittest.TestCase):
    def test_anonymous_cannot_read_or_submit(self):
        with httpx.Client(timeout=15) as client:
            for path in ['/vegetation/layers','/vegetation/cells']:
                self.assertEqual(client.get(API+path).status_code,401)
            self.assertEqual(client.post(API+'/analysis/vegetation/runs',json={}).status_code,401)

@unittest.skipUnless(os.environ.get('THERMA_REAL_VEGETATION')=='1','Requires exact approved REAL study and retained Sentinel originals')
class VegetationAcceptance(unittest.TestCase):
    def test_real_processing_publication_context_tiles_scope_and_thermal_preservation(self):
        planner,_=token('planner');outsider,_=token('outsider')
        with connect() as db:
            optical=str(db.execute("SELECT id FROM therma.acquired_asset WHERE project_id=%s AND provider='SENTINEL2' AND asset_name='red' AND item_id='S2A_40RBN_20230930_0_L2A'",(PROJECT,)).fetchone()[0])
            before=db.execute("SELECT cell_id,value,null_reason,valid_fraction FROM therma.tile_cell WHERE run_id='9a3eb735-150b-4eeb-b19a-a2949d63266b' ORDER BY ordinal").fetchall()
        self.assertEqual(len(before),1055);self.assertEqual(sum(row[1] is not None for row in before),708)
        with httpx.Client(timeout=35,headers={'Authorization':'Bearer '+planner}) as client:
            request={'projectId':PROJECT,'aoiVersionId':AOI,'opticalAssetId':optical}
            for change in [{'aoiVersionId':str(uuid.uuid4())},{'opticalAssetId':str(uuid.uuid4())},{'gridMeters':30}]:
                response=client.post(API+'/analysis/vegetation/runs',json={**request,**change},headers={'Idempotency-Key':uuid.uuid4().hex})
                self.assertIn(response.status_code,[400,422],response.text)
            self.assertEqual(client.post(API+'/analysis/vegetation/runs',json=request,headers={'Authorization':'Bearer '+outsider,'Idempotency-Key':uuid.uuid4().hex}).status_code,404)
            key='approved-vegetation-a03-v1'+os.environ.get('THERMA_VEGETATION_SUFFIX','')
            response=client.post(API+'/analysis/vegetation/runs',json=request,headers={'Idempotency-Key':key});self.assertEqual(response.status_code,202,response.text);job=response.json()
            self.assertEqual(client.post(API+'/analysis/vegetation/runs',json=request,headers={'Idempotency-Key':key}).json()['id'],job['id'])
            print(json.dumps({'jobId':job['id'],'runId':job['runId']}),flush=True)
            deadline=time.monotonic()+600
            while job['state'] in ['QUEUED','RUNNING','VALIDATING'] and time.monotonic()<deadline:
                time.sleep(2);job=client.get(API+'/jobs/'+job['id']).json()
            self.assertEqual(job['state'],'SUCCEEDED',job)
            run=job['runId'];response=client.get(API+'/runs/'+run+'/manifest');self.assertEqual(response.status_code,200,response.text);manifest=response.json()
            jsonschema.validate(manifest,{'$ref':'#/components/schemas/RunManifest','components':CONTRACT['components']})
            summary=manifest['result']['summary'];self.assertEqual(summary['acceptedCells'],699);self.assertEqual(summary['aoiCells'],1055)
            self.assertLess(summary['minimumNdvi'],0);self.assertIsNone(summary['canopyFraction']);self.assertEqual(summary['independentValidation'],'NOT_PERFORMED')
            cover=summary['landCover'];self.assertEqual(cover['sourceVintage'],2021);self.assertFalse(cover['historicalAlignment']);self.assertFalse(cover['studyPeriodInferenceEnabled'])
            self.assertGreater(cover['acceptedCells'],0);self.assertGreater(cover['validClassifiedAreaFraction'],.7)
            self.assertAlmostEqual(sum(cover['classFractionOfAoi'].values()),cover['validClassifiedAreaFraction'],places=6)
            assets=manifest['result']['assets'];self.assertEqual(len(assets),6)
            context=next(a for a in assets if a['asset']=='worldcover-map.tif');self.assertEqual(context['metadata']['license'],'CC-BY-4.0');self.assertIn(context['metadata']['upstreamChecksum'],['S3_ETAG_MD5','NOT_PROVIDED']);self.assertTrue(context['metadata']['etag'])
            self.assertEqual(manifest['geometrySha256'],'49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124')
            response=client.get(API+'/vegetation/layers',params={'projectId':PROJECT,'aoiVersionId':AOI});self.assertEqual(response.status_code,200);self.assertTrue(any(i['runId']==run for i in response.json()['items']))
            jsonschema.validate(response.json(),{'$ref':'#/components/schemas/VegetationLayerPage','components':CONTRACT['components']})
            cells=[];cursor=0
            while cursor is not None:
                response=client.get(API+'/vegetation/cells',params={'projectId':PROJECT,'runId':run,'cursor':cursor,'limit':100});self.assertEqual(response.status_code,200,response.text)
                page=response.json();jsonschema.validate(page,{'$ref':'#/components/schemas/VegetationCellPage','components':CONTRACT['components']});cells.extend(page['items']);cursor=page['nextCursor']
            self.assertEqual(len(cells),1055);self.assertEqual(sum(c['value'] is not None for c in cells),699)
            self.assertEqual({c['cell_id'] for c in cells},{r[0] for r in before})
            self.assertTrue(all((c['value'] is None)==(c['null_reason'] is not None) for c in cells))
            self.assertTrue(all((c['class_fractions'] is None)==(c['land_cover_null_reason'] is not None) for c in cells))
            for path in ['/vegetation/cells','/tiles/raster/12/2667/1760','/tiles/vector/12/2667/1760']:
                self.assertEqual(client.get(API+path,params={'projectId':PROJECT,'runId':run},headers={'Authorization':'Bearer '+outsider}).status_code,404)
            # Tile containing the AOI; real PNG and MVT are checked against the exact cell table.
            import math
            z=13;x=int((54.41+180)/360*2**z);lat=math.radians(24.49);y=int((1-math.asinh(math.tan(lat))/math.pi)/2*2**z)
            png=client.get(f'{API}/tiles/raster/{z}/{x}/{y}',params={'projectId':PROJECT,'runId':run});self.assertEqual(png.status_code,200,png.text if png.status_code!=200 else '')
            self.assertEqual(png.headers['cache-control'],'no-store');image=Image.open(BytesIO(png.content));self.assertEqual(image.size,(256,256));self.assertGreater(image.getchannel('A').getextrema()[1],0)
            vector=client.get(f'{API}/tiles/vector/{z}/{x}/{y}',params={'projectId':PROJECT,'runId':run});self.assertEqual(vector.status_code,200)
            features=mapbox_vector_tile.decode(vector.content)['vegetation_cells']['features'];self.assertGreater(len(features),0)
            expected={c['cell_id']:c for c in cells}
            for feature in features:
                properties=feature['properties'];c=expected[properties['cell_id']]
                if c['value'] is not None:self.assertAlmostEqual(properties['ndvi'],c['value'],places=6)
                else:self.assertEqual(properties['null_reason'],c['null_reason'])
            print(json.dumps({'runId':run,'summary':summary,'contextSource':context}),flush=True)
        with connect() as db:
            after=db.execute("SELECT cell_id,value,null_reason,valid_fraction FROM therma.tile_cell WHERE run_id='9a3eb735-150b-4eeb-b19a-a2949d63266b' ORDER BY ordinal").fetchall()
        self.assertEqual(before,after)

if __name__=='__main__':unittest.main(verbosity=2)
