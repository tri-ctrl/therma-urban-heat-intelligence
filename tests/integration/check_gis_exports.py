"""Authorized retained-study GIS exports/version comparisons; no scientific execution."""
import hashlib,json,os,unittest
import httpx
from check_workspace import API,token
from check_database import connect
from check_hotspots import schema
from check_spatial_context import PROJECT,AOI,HOTSPOT,CATALOGUE
from check_heat_profile import LST,VEGETATION
@unittest.skipUnless(os.environ.get('THERMA_REAL_GIS')=='1','Retained real study required')
class GisExports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        jwt,_=token('planner');cls.client=httpx.Client(timeout=30,headers={'Authorization':'Bearer '+jwt})
        with connect() as db:
            cls.component=db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()[0]
            cls.cell,cls.value,cls.geom=db.execute('SELECT cell_id,value,ST_AsGeoJSON(ST_Transform(geom,4326),9)::json FROM therma.tile_cell WHERE run_id=%s AND value IS NOT NULL ORDER BY cell_id LIMIT 1',(LST,)).fetchone()
        cls.body=dict(projectId=PROJECT,aoiVersionId=AOI,thermalRunId=LST,opticalRunId=VEGETATION,hotspotRunId=HOTSPOT,catalogueRunId=CATALOGUE,componentId=cls.component,basemapId='offline-light',purpose='RESEARCH_EXPORT',includeGeometry=True,feature=dict(kind='thermal',runId=LST,id=cls.cell))
    @classmethod
    def tearDownClass(cls):cls.client.close()
    def test_01_exact_research_export_hash_sources_geometry_and_restrictions(self):
        r=self.client.post(API+'/gis/exports',json=self.body);self.assertEqual(r.status_code,200,r.text);d=r.json();schema(d,'GisExport')
        content=d['contentJson'].encode();self.assertEqual(hashlib.sha256(content).hexdigest(),d['contentSha256']);self.assertEqual(len(content),d['contentBytes']);e=json.loads(content)
        self.assertEqual(e['geometry'],self.geom);self.assertEqual(e['selectedFeature']['items'][0]['value'],self.value);self.assertEqual(e['componentId'],self.component)
        self.assertEqual(e['comparabilityStatus'],'DRAFT');self.assertEqual(e['independentValidation'],'NOT_PERFORMED');self.assertTrue(e['mapSnapshotAllowed']);self.assertFalse(e['product']['operationalUse']);self.assertEqual(d['product']['state'],'EXPLORATORY')
        self.assertEqual(len(e['sourceLineage']),4);self.assertTrue(e['attribution'])
        for purpose in ['SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']:self.assertEqual(self.client.post(API+'/gis/exports',json={**self.body,'purpose':purpose}).status_code,409)
        self.assertEqual(self.client.post(API+'/gis/exports',json={**self.body,'exportClass':'SCIENTIFICALLY_REVIEWED'}).status_code,400)
        self.assertEqual(self.client.post(API+'/gis/exports',json={**self.body,'basemapId':'unapproved-imagery'}).status_code,422)
        self.assertEqual(self.client.post(API+'/gis/exports',json={**self.body,'feature':dict(kind='urban',runId=LST,id=self.cell)}).status_code,422)
    def test_02_membership_and_exact_aoi(self):
        self.assertEqual(httpx.post(API+'/gis/exports',json=self.body).status_code,401)
        outsider,_=token('outsider');self.assertEqual(httpx.post(API+'/gis/exports',json=self.body,headers={'Authorization':'Bearer '+outsider}).status_code,404)
        self.assertEqual(self.client.post(API+'/gis/exports',json={**self.body,'aoiVersionId':'00000000-0000-4000-8000-000000000000'}).status_code,404)
    def test_03_immutable_version_comparison_geometry_only(self):
        with connect() as db:
            row=db.execute('SELECT predecessor_version_id,id FROM therma.scenario_version WHERE project_id=%s AND aoi_version_id=%s AND predecessor_version_id IS NOT NULL ORDER BY id LIMIT 1',(PROJECT,AOI)).fetchone()
        self.assertIsNotNone(row,'Existing retained proposal versions required');first,second=map(str,row)
        path=API+f'/scenarios/{first}/versions/{second}/comparison';r=self.client.get(path,params={'projectId':PROJECT});self.assertEqual(r.status_code,200,r.text);d=r.json();schema(d,'ProposalVersionComparison')
        self.assertEqual(d['first']['scenarioId'],d['second']['scenarioId']);self.assertIsNone(d['temperatureReduction']['value']);self.assertIsNone(d['shadeBenefit']['value']);self.assertGreater(d['geometry']['firstAreaM2'],0)
        for purpose in ['SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']:self.assertEqual(self.client.get(path,params={'projectId':PROJECT,'purpose':purpose}).status_code,409)
if __name__=='__main__':unittest.main(verbosity=2)
