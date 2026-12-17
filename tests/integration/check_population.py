"""Targeted local REAL population checks; read-only retained publications, no acquisitions."""
import hashlib,json,math,unittest,uuid
from pathlib import Path
import httpx
from check_workspace import API, token
from check_database import connect
from check_spatial_context import PROJECT, AOI, CATALOGUE
from check_heat_profile import LST, VEGETATION

RUN='8b831675-c538-4243-b846-70c45c151681'
BASE={'projectId':PROJECT,'aoiVersionId':AOI,'populationRunId':RUN,'thermalRunId':LST,'opticalRunId':VEGETATION,'bufferMeters':100,'purpose':'RESEARCH'}
OUT=Path('/evidence/extension')

class PopulationRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        planner,_=token('planner');outsider,_=token('outsider');cls.outsider=outsider
        cls.client=httpx.Client(base_url=API,timeout=40,headers={'Authorization':'Bearer '+planner})
    @classmethod
    def tearDownClass(cls):cls.client.close()
    def post(self,body):
        r=self.client.post('/population/summaries',json=body);self.assertEqual(r.status_code,200,r.text);return r.json()
    def test_01_population_metadata_and_single_date_aoi(self):
        r=self.client.get('/population/datasets',params={'projectId':PROJECT,'aoiVersionId':AOI});self.assertEqual(r.status_code,200,r.text)
        source=next(i for i in r.json()['items'] if i['runId']==RUN)
        self.assertEqual(source['product']['referenceYear'],2020);self.assertFalse(source['product']['redistributionAllowed'])
        summary=self.post(BASE)
        self.assertAlmostEqual(summary['knownContribution'],5685.890964005543,places=6)
        self.assertAlmostEqual(summary['validCoverageFraction'],.920679,places=5)
        self.assertIsNone(summary['residentialPopulationProxy']);self.assertIsNone(summary['densityPerKm2WholeSelection'])
        self.assertEqual(summary['populationReferenceYear'],2020)
        self.assertEqual(summary['method']['areaCrs'],'EPSG:6933')
        self.assertIsNone(summary['vegetationContext'])
        self.assertEqual(summary['opticalContextNullReason'],'NDVI_SPATIAL_CONTEXT_REQUIRES_SELECTED_FACILITY')
        self.assertEqual(summary['independentValidation'],'NOT_PERFORMED');self.assertEqual(summary['dataMode'],'REAL')
        self.assertIsNotNone(summary['thermalOverlap']['populationWeightedObservedSurfaceTemperatureC'])
        self.assertLessEqual(summary['thermalOverlap']['populationOnJointSupport'],summary['knownContribution'])
        self.assertLessEqual(summary['thermalOverlap']['jointCoverageFraction'],summary['validCoverageFraction']+1e-9)
        self.assertIn('2023',summary['thermalSource']['sourceAcquiredAt'])
        self.assertIn('different reference dates',' '.join(summary['limitations']))
        self.assertTrue(all(d['geometry']['type'] in ('Polygon','MultiPolygon') for d in summary['thermalOverlap']['distribution']))
        (OUT/'api-aoi-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    def test_02_facility_context_existing_categories_and_buffers(self):
        with connect() as db:
            rows=db.execute("SELECT DISTINCT ON (category) id::text,category FROM therma.urban_object CROSS JOIN LATERAL jsonb_array_elements_text(categories) category WHERE run_id=%s AND category IN ('SCHOOL','HOSPITAL','PARK','BUS_STOP','PEDESTRIAN_PATH') ORDER BY category,id",(CATALOGUE,)).fetchall()
        results=[]
        for object_id,category in rows:
            for radius in (100,300,500):
                result=self.post({**BASE,'catalogueRunId':CATALOGUE,'objectId':object_id,'bufferMeters':radius})
                self.assertEqual(result['facility']['id'],object_id);self.assertIn(category,result['facility']['categories'])
                self.assertIsNone(result['facility']['occupancy']);self.assertIn('source_sha256',result['facility']);self.assertIn('sourceSummary',result['facility'])
                self.assertGreaterEqual(result['validCoverageFraction'],0)
                if result['validCoverageFraction']==0:self.assertIsNone(result['knownContribution'])
                self.assertIn('vegetationContext',result);results.append({'objectId':object_id,'category':category,'bufferMeters':radius,'summary':result})
        self.assertGreater(len(rows),0)
        (OUT/'facility-context.json').write_text(json.dumps(results,indent=2)+'\n')
    def test_03_polygon_partitions_boundary_and_thermal_cell(self):
        with connect() as db:
            # Partition native support in the same metric CRS, then transform queries to WGS84.
            geometries=db.execute("WITH a AS (SELECT ST_Envelope(geom) e FROM control.aoi_version WHERE id=%s) SELECT ST_AsGeoJSON(ST_MakeEnvelope(ST_XMin(e),ST_YMin(e),(ST_XMin(e)+ST_XMax(e))/2,ST_YMax(e),4326),15),ST_AsGeoJSON(ST_MakeEnvelope((ST_XMin(e)+ST_XMax(e))/2,ST_YMin(e),ST_XMax(e),ST_YMax(e),4326),15) FROM a",(AOI,)).fetchone()
            cell=db.execute('SELECT cell_id FROM therma.tile_cell WHERE run_id=%s AND value IS NOT NULL ORDER BY ordinal LIMIT 1',(LST,)).fetchone()[0]
        whole=self.post({**BASE,'thermalRunId':None,'opticalRunId':None})
        parts=[self.post({**BASE,'geometry':json.loads(g),'thermalRunId':None,'opticalRunId':None}) for g in geometries]
        self.assertAlmostEqual(math.fsum(p['knownContribution'] for p in parts),whole['knownContribution'],places=6)
        selected=self.post({**BASE,'thermalCellId':cell})
        self.assertGreater(selected['requestedAreaM2'],0);self.assertLessEqual(selected['requestedAreaM2'],10000.01)
        # Outside AOI within allowed vicinity returns explicit unavailable, never zero population.
        outside={'type':'Polygon','coordinates':[[[54.380,24.480],[54.381,24.480],[54.381,24.481],[54.380,24.481],[54.380,24.480]]]}
        r=self.client.post('/population/summaries',json={**BASE,'geometry':outside});self.assertEqual(r.status_code,200,r.text)
        self.assertIsNone(r.json()['knownContribution']);self.assertEqual(r.json()['nullReason'],'OUTSIDE_AUTHORIZED_AOI')
        bad={'type':'Polygon','coordinates':[[[54.4,24.4],[54.41,24.41],[54.4,24.41],[54.41,24.4],[54.4,24.4]]]}
        self.assertEqual(self.client.post('/population/summaries',json={**BASE,'geometry':bad}).status_code,422)
    def test_04_auth_scope_mode_and_release(self):
        self.assertEqual(httpx.get(API+'/population/datasets').status_code,401)
        self.assertEqual(self.client.post('/population/summaries',json=BASE,headers={'Authorization':'Bearer '+self.outsider}).status_code,404)
        for patch in ({'aoiVersionId':str(uuid.uuid4())},{'populationRunId':str(uuid.uuid4())}):self.assertEqual(self.client.post('/population/summaries',json={**BASE,**patch}).status_code,404)
        with connect() as db:
            synthetic=db.execute("SELECT p.id::text,v.id::text FROM control.project p JOIN control.aoi_version v ON v.project_id=p.id WHERE p.data_mode='SYNTHETIC' LIMIT 1").fetchone()
        if synthetic:
            self.assertEqual(self.client.post('/population/summaries',json={**BASE,'projectId':synthetic[0],'aoiVersionId':synthetic[1]}).status_code,404)
        for purpose in ('RESEARCH_EXPORT','SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE'):
            self.assertEqual(self.client.post('/population/summaries',json={**BASE,'purpose':purpose}).status_code,409)
        self.assertEqual(self.client.post('/population/exports',json=BASE).status_code,409)
        metadata=self.client.get('/population/exports/metadata',params={'projectId':PROJECT,'aoiVersionId':AOI,'runId':RUN});self.assertEqual(metadata.status_code,200,metadata.text)
        envelope=metadata.json();self.assertEqual(hashlib.sha256(envelope['contentJson'].encode()).hexdigest(),envelope['contentSha256']);self.assertNotIn('knownContribution',envelope['contentJson'])
        export=self.client.post('/gis/exports',json={'projectId':PROJECT,'aoiVersionId':AOI,'thermalRunId':LST,'populationRunId':RUN,'basemapId':'offline-light','includeGeometry':False,'purpose':'RESEARCH_EXPORT'})
        self.assertEqual(export.status_code,200,export.text);self.assertFalse(json.loads(export.json()['contentJson'])['mapSnapshotAllowed'])
    def test_05_authorized_population_tiles(self):
        # WebMercator tile containing the retained study; no unrelated provider calls.
        z=14;lon=54.407;lat=24.493;x=int((lon+180)/360*2**z);y=int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*2**z)
        params={'projectId':PROJECT,'aoiVersionId':AOI,'runId':RUN}
        from PIL import Image
        import io
        for kind in ('count','density'):
            path=f'/population/tiles/{kind}/{z}/{x}/{y}'
            r=self.client.get(path,params=params);self.assertEqual(r.status_code,200,r.text[:300] if r.status_code!=200 else '')
            self.assertEqual(r.headers['content-type'],'image/png');image=Image.open(io.BytesIO(r.content));self.assertIsNotNone(image.getchannel('A').getbbox())
            (OUT/f'population-{kind}-tile.png').write_bytes(r.content)
            self.assertEqual(self.client.get(path,params=params,headers={'Authorization':'Bearer '+self.outsider}).status_code,404)
            self.assertEqual(httpx.get(API+path,params=params).status_code,401)

if __name__=='__main__':unittest.main(verbosity=2)
