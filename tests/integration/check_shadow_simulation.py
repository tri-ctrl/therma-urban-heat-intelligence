"""Focused read-only production shadow checks. No datasets, jobs or records created."""
import json,uuid,unittest
from pathlib import Path
import httpx,jsonschema
from shapely.geometry import shape
from shapely.ops import unary_union
from check_workspace import API,token,CONTRACT
from check_database import connect
from check_spatial_context import PROJECT,AOI,CATALOGUE
OUT=Path('/evidence')
BASE=dict(projectId=PROJECT,aoiVersionId=AOI,catalogueRunId=CATALOGUE,bufferMeters=0,date='2026-12-16',localTime='09:00',timezone='Asia/Dubai',purpose='RESEARCH')
class ShadowRuntime(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  planner,_=token('planner');cls.outsider,_=token('outsider');cls.client=httpx.Client(base_url=API,timeout=75,headers={'Authorization':'Bearer '+planner})
  with connect() as db:
   cls.rows=db.execute("SELECT id::text,tags,categories,ST_AsGeoJSON(geom,15),ST_AsGeoJSON(ST_Transform(geom,6933),15) FROM therma.urban_object WHERE project_id=%s AND run_id=%s",(PROJECT,CATALOGUE)).fetchall()
   cls.buildings=[(i,t,shape(json.loads(g)),shape(json.loads(m))) for i,t,c,g,m in cls.rows if 'BUILDING' in c and shape(json.loads(g)).geom_type in ['Polygon','MultiPolygon']]
   cls.school=next(i for i,t,c,g,m in cls.rows if 'SCHOOL' in c)
  cls.union=unary_union([m for _,_,_,m in cls.buildings])
 @classmethod
 def tearDownClass(cls):cls.client.close()
 def simulate(self,**patch):
  r=self.client.post('/gis/shadows',json={**BASE,**patch});self.assertEqual(r.status_code,200,r.text);d=r.json();jsonschema.validate(d,{'$ref':'#/components/schemas/ShadowResult','components':CONTRACT['components']});return d
 def metric(self,g,crs=6933):
  with connect() as db:return shape(json.loads(db.execute('SELECT ST_AsGeoJSON(ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),%s),15)',(json.dumps(g),crs)).fetchone()[0]))
 def test_01_actual_support_independent_eligibility_union_ground_and_sources(self):
  r=self.simulate();self.assertEqual(len(self.buildings),192);self.assertEqual(r['eligibleObjectCount'],72);self.assertEqual(r['unknownHeightCount'],114);self.assertEqual(r['excludedObjectCount'],121)
  self.assertEqual(len(r['buildingLayer']['features']),192);self.assertEqual(r['inventoryCompleteness'],'UNKNOWN');self.assertEqual(r['status'],'PARTIAL')
  eligible=[f for f in r['buildingLayer']['features'] if f['properties']['eligible']];self.assertEqual(len(eligible),72)
  for f in eligible:
   p=f['properties'];self.assertGreater(p['heightM'],p['baseM']);self.assertGreaterEqual(p['baseM'],0);self.assertTrue(p['heightSource']);self.assertIn(p['heightClass'],['EXPLICIT_SOURCE_HEIGHT','SOURCE_MODELLED_HEIGHT'])
  actual=unary_union([self.metric(f['geometry']) for f in r['shadowLayer']['features']]);aoi=self.metric(r['supportedGeometry'])
  self.assertTrue(actual.is_valid)
  projected=unary_union([self.metric(f['geometry'],32640) for f in r['shadowLayer']['features']]);receiver=self.metric(r['supportedGeometry'],32640)
  buildings=unary_union([self.metric(g.__geo_interface__,32640) for _,_,g,_ in self.buildings])
  self.assertLess(projected.difference(receiver).area,.001);self.assertLess(projected.intersection(buildings).area,.001)
  self.assertAlmostEqual(actual.area,r['modelledShadowIntersectionAreaM2'],places=3);self.assertAlmostEqual(actual.area/aoi.area,r['modelledShadowAreaFraction'],places=9)
  self.assertGreater(r['maximumShadowLengthM'],0);self.assertEqual(len(r['source']['manifestSha256']),64);self.assertFalse(r['exportAllowed']);self.assertEqual(r['independentValidation'],'NOT_PERFORMED');self.assertEqual(r['comparabilityStatus'],'DRAFT')
  (OUT/'real-morning.json').write_text(json.dumps(r,indent=2)+'\n')
 def test_02_timezone_time_direction_change_and_nighttime(self):
  morning=self.simulate();equivalent=self.simulate(localTime='05:00',timezone='UTC');self.assertEqual(morning['simulation']['timeUtc'],equivalent['simulation']['timeUtc']);self.assertEqual(morning['shadowLayer'],equivalent['shadowLayer'])
  midday=self.simulate(localTime='12:00');afternoon=self.simulate(localTime='15:00');self.assertLess(morning['solar']['azimuthDegrees'],midday['solar']['azimuthDegrees']);self.assertLess(midday['solar']['azimuthDegrees'],afternoon['solar']['azimuthDegrees']);self.assertNotEqual(morning['shadowLayer'],afternoon['shadowLayer'])
  for name,data in [('midday',midday),('afternoon',afternoon)]: (OUT/f'real-{name}.json').write_text(json.dumps(data,indent=2)+'\n')
  night=self.simulate(localTime='00:00');self.assertEqual(night['status'],'UNSUPPORTED');self.assertEqual(night['nullReason'],'SUN_BELOW_HORIZON');self.assertIsNone(night['modelledShadowAreaFraction']);self.assertEqual(night['shadowLayer']['features'],[]);self.assertFalse(night['solar']['daylightAvailable'])
 def test_03_requested_polygon_building_and_facility_buffers(self):
  all=self.simulate();polygon=all['shadowLayer']['features'][0]['geometry']
  # A small WGS84 rectangle crossing actual supported shadow (bounded public polygon contract).
  p=shape(polygon).representative_point();ring=[[p.x-.0001,p.y-.0001],[p.x+.0001,p.y-.0001],[p.x+.0001,p.y+.0001],[p.x-.0001,p.y+.0001],[p.x-.0001,p.y-.0001]]
  r=self.simulate(geometry={'type':'Polygon','coordinates':[ring]});self.assertGreater(r['modelledShadowIntersectionAreaM2'],0);self.assertLess(r['modelledShadowIntersectionAreaM2'],all['modelledShadowIntersectionAreaM2']);self.assertEqual(r['eligibleObjectCount'],72)
  caster=next(f['properties']['id'] for f in all['buildingLayer']['features'] if f['properties']['eligible']);r=self.simulate(objectId=caster);self.assertAlmostEqual(r['modelledShadowIntersectionAreaM2'],0,places=4)
  facility=self.simulate(objectId=self.school,bufferMeters=300);self.assertGreater(facility['requestedAreaM2'],0);self.assertEqual(facility['eligibleObjectCount'],72);self.assertLessEqual(facility['modelledShadowAreaFraction'],1)
  (OUT/'real-facility-buffer.json').write_text(json.dumps(facility,indent=2)+'\n')
  # Invalid geometry remains explicit; no substituted zero result.
  for patch in [{'geometry':{'type':'Point','coordinates':[54.4,24.5]}},{'bufferMeters':200},{'localTime':'12:01'},{'timezone':'Invalid/Zone'},{'date':'2026-02-30'}]:self.assertEqual(self.client.post('/gis/shadows',json={**BASE,**patch}).status_code,422)
 def test_04_authorization_data_isolation_and_release(self):
  self.assertEqual(httpx.post(API+'/gis/shadows',json=BASE).status_code,401);self.assertEqual(self.client.post('/gis/shadows',json=BASE,headers={'Authorization':'Bearer '+self.outsider}).status_code,404)
  for key in ['projectId','aoiVersionId','catalogueRunId','objectId']:self.assertEqual(self.client.post('/gis/shadows',json={**BASE,key:str(uuid.uuid4())}).status_code,404)
  for purpose in ['RESEARCH_EXPORT','SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']:self.assertEqual(self.client.post('/gis/shadows',json={**BASE,'purpose':purpose}).status_code,409)
  with connect() as db:synthetic=db.execute("SELECT p.id::text,v.id::text FROM control.project p JOIN control.aoi_version v ON v.project_id=p.id WHERE p.data_mode='SYNTHETIC' LIMIT 1").fetchone()
  self.assertEqual(self.client.post('/gis/shadows',json={**BASE,'projectId':synthetic[0],'aoiVersionId':synthetic[1]}).status_code,404)
if __name__=='__main__':unittest.main(verbosity=2)
