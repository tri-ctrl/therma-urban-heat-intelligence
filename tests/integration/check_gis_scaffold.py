"""Fresh-install GIS tables/authorization and explicit SYNTHETIC metric fixtures only."""
import json,os,unittest
import httpx
from check_workspace import API,token
from check_database import connect
from check_hotspots import schema
@unittest.skipUnless(os.environ.get('THERMA_GIS_SCAFFOLD')=='1','Isolated fresh-install fixture opt-in required')
class GisScaffold(unittest.TestCase):
    def test_empty_synthetic_study_registry_metric_query_and_export_denial(self):
        jwt,_=token('planner')
        with httpx.Client(timeout=20,headers={'Authorization':'Bearer '+jwt}) as c:
            r=c.post(API+'/projects',json={'name':'SYNTHETIC GIS installation fixture','dataMode':'SYNTHETIC'});self.assertEqual(r.status_code,201,r.text);project=r.json()['id']
            with connect() as db:
                aoi=db.execute('SELECT ST_AsGeoJSON(ST_Transform(ST_MakeEnvelope(235000,2710000,237000,2712000,32640),4326),15)::json').fetchone()[0]
                square=db.execute('SELECT ST_AsGeoJSON(ST_Transform(ST_MakeEnvelope(235500,2710500,235600,2710600,32640),4326),15)::json').fetchone()[0]
            r=c.post(API+f'/projects/{project}/aois',json={'name':'SYNTHETIC two kilometre metric fixture','geometry':aoi});self.assertEqual(r.status_code,201,r.text);version=r.json()['id'];scope={'projectId':project,'aoiVersionId':version}
            r=c.get(API+'/gis/basemaps',params={'projectId':project});self.assertEqual(r.status_code,200,r.text);schema(r.json(),'BasemapRegistry');self.assertEqual(len(r.json()['items']),2)
            r=c.get(API+'/study/snapshot',params=scope);self.assertEqual(r.status_code,200,r.text);schema(r.json(),'StudySnapshot');self.assertEqual(r.json()['thermal'],[]);self.assertIsNone(r.json()['scientificallyAcceptedObservationCount'])
            r=c.post(API+'/gis/query',json={**scope,'geometry':square,'radiusMeters':0});self.assertEqual(r.status_code,200,r.text);schema(r.json(),'GisQueryResult');self.assertAlmostEqual(r.json()['areaM2'],10000,delta=.01);self.assertEqual(r.json()['objectsNullReason'],'NO_CATALOGUE_SELECTED')
            r=c.post(API+'/gis/exports',json={**scope,'basemapId':'offline-light','purpose':'RESEARCH_EXPORT','includeGeometry':False});self.assertEqual(r.status_code,422,r.text)
            outsider,_=token('outsider');self.assertEqual(httpx.get(API+'/gis/basemaps',params={'projectId':project},headers={'Authorization':'Bearer '+outsider}).status_code,404)
            self.assertEqual(c.put(API+'/gis/basemaps/denied',params={'projectId':project},json={}).status_code,403)
if __name__=='__main__':unittest.main(verbosity=2)
