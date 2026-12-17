"""Read-only real GIS rendering/identification/measurement and isolation acceptance."""
import math,os,unittest
import mapbox_vector_tile
import httpx
from check_workspace import API,token
from check_database import connect
from check_hotspots import schema
from check_spatial_context import PROJECT,AOI,HOTSPOT,CATALOGUE
from check_heat_profile import LST,VEGETATION

@unittest.skipUnless(os.environ.get('THERMA_REAL_GIS')=='1','Retained approved REAL study required')
class GisLayers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        jwt,_=token('planner');cls.client=httpx.Client(timeout=25,headers={'Authorization':'Bearer '+jwt})
        cls.scope=dict(projectId=PROJECT,aoiVersionId=AOI)
    @classmethod
    def tearDownClass(cls):cls.client.close()
    def get(self,path,**query):
        r=self.client.get(API+path,params={**self.scope,**query});self.assertEqual(r.status_code,200,r.text[:1000]);return r.json()
    def test_01_exact_authoritative_features_and_bounded_tiles(self):
        with connect() as db:
            cell,value,fraction=db.execute('SELECT cell_id,value,valid_fraction FROM therma.tile_cell WHERE run_id=%s AND value IS NOT NULL ORDER BY cell_id LIMIT 1',(LST,)).fetchone()
            component=db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()[0]
        d=self.get('/gis/features',runId=LST,kind='thermal',id=cell,limit=1);schema(d,'GisFeaturePage');self.assertEqual(d['items'][0]['value'],value);self.assertEqual(d['items'][0]['valid_fraction'],fraction)
        self.assertEqual(d['unit'],'degree_Celsius');self.assertEqual(d['sourceSummary']['sourceAcquiredAt'],'2023-09-24T06:46:36.654178Z')
        for kind,run in [('thermal',LST),('optical',VEGETATION),('cover',VEGETATION),('persistence',HOTSPOT),('hotspot',HOTSPOT),('urban',CATALOGUE)]:
            page=self.get('/gis/features',runId=run,kind=kind,limit=2);schema(page,'GisFeaturePage');self.assertTrue(page['items']);self.assertLessEqual(len(page['items']),2)
            with connect() as db:
                table='therma.urban_object' if kind=='urban' else 'therma.hotspot_component' if kind=='hotspot' else 'therma.hotspot_cell' if kind=='persistence' else 'therma.tile_cell'
                lon,lat=db.execute(f'SELECT ST_X(ST_Transform(ST_Centroid(geom),4326)),ST_Y(ST_Transform(ST_Centroid(geom),4326)) FROM {table} WHERE run_id=%s ORDER BY 1 LIMIT 1',(run,)).fetchone()
            z=14;x=int((lon+180)/360*(1<<z));y=int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*(1<<z))
            r=self.client.get(API+f'/gis/tiles/{kind}/{z}/{x}/{y}',params={**self.scope,'runId':run});self.assertEqual(r.status_code,200,r.text[:200] if r.status_code!=200 else '');self.assertIn('application/vnd.mapbox-vector-tile',r.headers['content-type']);self.assertLessEqual(len(r.content),2097152)
            decoded=mapbox_vector_tile.decode(r.content);self.assertTrue(decoded['features']['features']);self.assertLessEqual(len(decoded['features']['features']),2000)
        for buffer in [0,100,300,500]:
            g=self.get('/gis/context-geometry',runId=HOTSPOT,componentId=component,bufferMeters=buffer);schema(g,'GisContextGeometry');self.assertGreater(g['coverage'],0);self.assertLessEqual(g['coverage'],1.00000001)
        filtered=self.get('/gis/features',runId=CATALOGUE,kind='urban',category='HOSPITAL',limit=100)
        self.assertTrue(all('HOSPITAL' in row['categories'] for row in filtered['items']))
        stats=self.get('/gis/statistics',runId=LST,kind='thermal');schema(stats,'GisStatistics');self.assertEqual(stats['summary']['valid'],708)
        extent=self.get('/gis/extent',runId=LST,kind='thermal');schema(extent,'GisExtent');self.assertEqual(extent['geometry']['type'],'Polygon');self.assertIsNone(extent['nullReason'])
        proposals=self.get('/scenarios',limit=25);schema(proposals,'ScenarioCatalogue');self.assertLessEqual(len(proposals['items']),25)
    def test_02_temporary_metric_geometry_and_rejection(self):
        with connect() as db:
            x,y=db.execute('SELECT ST_X(ST_Transform(ST_Centroid(geom),4326)),ST_Y(ST_Transform(ST_Centroid(geom),4326)) FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()
        body={**self.scope,'catalogueRunId':CATALOGUE,'geometry':{'type':'Point','coordinates':[x,y]},'radiusMeters':100,'category':''}
        r=self.client.post(API+'/gis/query',json=body);self.assertEqual(r.status_code,200,r.text);d=r.json();schema(d,'GisQueryResult');self.assertAlmostEqual(d['areaM2'],math.pi*10000,delta=250);self.assertLessEqual(len(d['items']),100)
        for geometry in [{'type':'Point','coordinates':[0,0]},{'type':'Polygon','coordinates':[[[x,y],[x,y],[x,y],[x,y]]]},{'type':'LineString','coordinates':[[x,y]]}]:
            r=self.client.post(API+'/gis/query',json={**body,'geometry':geometry,'radiusMeters':0});self.assertEqual(r.status_code,422,r.text)
        r=self.client.post(API+'/gis/query',json={**body,'radiusMeters':250});self.assertEqual(r.status_code,422,r.text)
    def test_03_membership_exact_source_and_admin_configuration(self):
        q={**self.scope,'kind':'urban','runId':CATALOGUE}
        self.assertEqual(self.client.get(API+'/gis/features',params={**q,'runId':LST}).status_code,404)
        self.assertEqual(self.client.get(API+'/gis/features',params={**q,'aoiVersionId':'00000000-0000-4000-8000-000000000000'}).status_code,404)
        self.assertEqual(httpx.get(API+'/gis/features',params=q).status_code,401)
        outsider,_=token('outsider');self.assertEqual(httpx.get(API+'/gis/features',params=q,headers={'Authorization':'Bearer '+outsider}).status_code,404)
        self.assertEqual(httpx.get(API+'/scenarios',params=self.scope,headers={'Authorization':'Bearer '+outsider}).status_code,404)
        self.assertEqual(self.client.get(API+'/scenarios',params={**self.scope,'cursor':'-'*36}).status_code,400)
        registry=self.get('/gis/basemaps');schema(registry,'BasemapRegistry');self.assertEqual([c['id'] for c in registry['items'][:2]],['offline-light','offline-dark'])
        self.assertEqual(self.client.put(API+'/gis/basemaps/unsafe',params={'projectId':PROJECT},json={}).status_code,403)
        self.assertEqual(self.client.get(API+'/gis/tiles/urban/19/0/0',params=q).status_code,400)

if __name__=='__main__':unittest.main(verbosity=2)
