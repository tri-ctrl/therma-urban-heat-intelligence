"""Focused read-only checks of retained vegetation; no ingestion, mutation or benchmarks."""
import json, unittest, uuid
from pathlib import Path
import httpx,jsonschema
from shapely.geometry import shape
from shapely.ops import unary_union
from check_workspace import API,token,CONTRACT
from check_database import connect
from check_spatial_context import PROJECT,AOI,CATALOGUE,HOTSPOT
from check_heat_profile import LST,VEGETATION
POPULATION='8b831675-c538-4243-b846-70c45c151681'
BASE=dict(projectId=PROJECT,aoiVersionId=AOI,catalogueRunId=CATALOGUE,bufferMeters=0,thermalRunId=LST,opticalRunId=VEGETATION,purpose='RESEARCH')
OUT=Path('/evidence')

class VegetationRuntime(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  planner,_=token('planner');cls.outsider,_=token('outsider');cls.client=httpx.Client(base_url=API,timeout=90,headers={'Authorization':'Bearer '+planner})
  with connect() as db:
   cls.aoi=shape(json.loads(db.execute('SELECT ST_AsGeoJSON(ST_Transform(geom,6933),15) FROM control.aoi_version WHERE id=%s',(AOI,)).fetchone()[0]))
   rows=db.execute('SELECT id::text,tags,categories,ST_AsGeoJSON(ST_Transform(geom,6933),15),ST_AsGeoJSON(geom,15) FROM therma.urban_object WHERE project_id=%s AND run_id=%s',(PROJECT,CATALOGUE)).fetchall()
   cls.vegetation=[dict(id=i,tags=t,metric=shape(json.loads(g)),geometry=json.loads(w)) for i,t,c,g,w in rows if t.get('natural') in ['wood','scrub','grassland','heath'] or t.get('landuse') in ['forest','grass','meadow','orchard','vineyard','plant_nursery']]
   cls.parks=[shape(json.loads(g)) for _,t,c,g,_ in rows if 'PARK' in c or t.get('leisure') in ['park','garden'] or t.get('landuse')=='recreation_ground']
   cls.school=next(i for i,t,c,g,w in rows if 'SCHOOL' in c)
   cls.lst={i:(v,shape(json.loads(g))) for i,v,g in db.execute('SELECT cell_id,value,ST_AsGeoJSON(ST_Transform(geom,6933),15) FROM therma.tile_cell WHERE project_id=%s AND run_id=%s',(PROJECT,LST))}
   cls.ndvi={i:(v,shape(json.loads(g))) for i,v,g in db.execute('SELECT cell_id,value,ST_AsGeoJSON(ST_Transform(geom,6933),15) FROM therma.tile_cell WHERE project_id=%s AND run_id=%s',(PROJECT,VEGETATION))}
   cls.cover=[(fractions,shape(json.loads(g))) for fractions,g in db.execute('SELECT v.class_fractions,ST_AsGeoJSON(ST_Transform(t.geom,6933),15) FROM therma.vegetation_context_cell v JOIN therma.tile_cell t USING(project_id,run_id,cell_id) WHERE v.project_id=%s AND v.run_id=%s AND v.class_fractions IS NOT NULL',(PROJECT,VEGETATION))]
  cls.union=unary_union([r['metric'].intersection(cls.aoi) for r in cls.vegetation]);cls.park_union=unary_union([g.intersection(cls.aoi) for g in cls.parks])
 @classmethod
 def tearDownClass(cls):cls.client.close()
 def profile(self,**patch):
  r=self.client.post('/gis/vegetation',json={**BASE,**patch});self.assertEqual(r.status_code,200,r.text);d=r.json();jsonschema.validate(d,{'$ref':'#/components/schemas/VegetationResult','components':CONTRACT['components']});return d
 def wgs(self,g):
  with connect() as db:return json.loads(db.execute('SELECT ST_AsGeoJSON(ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(%s),6933),4326),15)',(json.dumps(g.__geo_interface__),)).fetchone()[0])
 def test_01_independent_equal_area_union_parks_and_semantic_separation(self):
  r=self.profile();m=r['mapped'];self.assertEqual(len(self.vegetation),11);self.assertEqual(len(self.parks),26)
  self.assertAlmostEqual(m['mappedVegetationAreaM2'],self.union.area,places=5);self.assertAlmostEqual(m['mappedVegetationRatio'],self.union.area/self.aoi.area,places=12)
  self.assertAlmostEqual(m['parkUnionAreaM2'],self.park_union.area,places=5);self.assertAlmostEqual(m['overlapRemovedAreaM2'],sum(row['metric'].intersection(self.aoi).area for row in self.vegetation)-self.union.area,places=5)
  self.assertEqual(m['inventoryCompleteness'],'UNKNOWN')
  for k in ['canopyAreaM2','canopyCoverageRatio','vegetationHeightM','treeCount','actualVegetationCoverageRatio']:self.assertIsNone(m[k])
  self.assertEqual(len(r['vegetationLayer']['features']),11);self.assertEqual(len(r['parkLayer']['features']),26)
  self.assertEqual(r['comparabilityStatus'],'DRAFT');self.assertEqual(r['independentValidation'],'NOT_PERFORMED');self.assertFalse(r['exportAllowed'])
  (OUT/'real-aoi-vegetation.json').write_text(json.dumps(r,indent=2)+'\n')
 def test_02_historical_mixture_estimates_and_valid_denominator(self):
  r=self.profile();c=r['historicalLandCover'];expected={}
  for fractions,g in self.cover:
   for code,fraction in fractions.items():expected[code]=expected.get(code,0)+g.intersection(self.aoi).area*fraction
  self.assertEqual(c['referenceYear'],2021);self.assertEqual(c['status'],'HISTORICAL_CONTEXT')
  self.assertAlmostEqual(c['validClassifiedAreaM2'],sum(expected.values()),places=5)
  for row in c['classes']:self.assertAlmostEqual(row['areaEstimateM2'],expected[row['code']],places=5)
  self.assertAlmostEqual(c['vegetationAreaEstimateM2'],sum(v for k,v in expected.items() if k in ['10','20','30','40','90','95','100']),places=5)
  self.assertLess(c['validCoverageFraction'],1);self.assertIn('within-cell mixture assumed',c['method'])
 def test_03_observed_thermal_ndvi_and_joint_spatial_support(self):
  r=self.profile()
  for key,source in [('lst',self.lst),('ndvi',self.ndvi)]:
   for result_key,support in [(key,self.aoi),(key+'OnMappedVegetation',self.union)]:
    values=[(v,g.intersection(support).area) for v,g in source.values() if v is not None];area=sum(a for _,a in values)
    self.assertAlmostEqual(r[result_key]['mean'],sum(v*a for v,a in values)/area,places=7);self.assertAlmostEqual(r[result_key]['validAreaM2'],area,places=4)
   self.assertTrue(r['sources'][key]['summary']['sourceAcquiredAt'].startswith('2023-'));self.assertEqual(len(r['sources'][key]['manifestSha256']),64)
  joints=[(v,self.ndvi[i][0],g.intersection(self.ndvi[i][1]).intersection(self.aoi)) for i,(v,g) in self.lst.items() if v is not None and i in self.ndvi and self.ndvi[i][0] is not None]
  a=sum(g.area for _,_,g in joints);self.assertAlmostEqual(r['jointContext']['validAreaM2'],a,places=4);self.assertAlmostEqual(r['jointContext']['meanLstC'],sum(v*g.area for v,_,g in joints)/a,places=7)
  self.assertAlmostEqual(r['jointContext']['mappedVegetationAreaM2'],sum(g.intersection(self.union).area for _,_,g in joints),places=5)
 def test_04_polygon_buffers_boundary_zero_and_nodata(self):
  g=self.vegetation[0]['metric'].envelope.buffer(10);r=self.profile(geometry=self.wgs(g));clipped=g.intersection(self.aoi)
  self.assertAlmostEqual(r['mapped']['mappedVegetationAreaM2'],self.union.intersection(g).area,places=3)
  for radius in [100,300,500]:
   r=self.profile(objectId=self.school,bufferMeters=radius);self.assertGreater(r['requestedAreaM2'],0);self.assertTrue(0<=r['aoiCoverageFraction']<=1)
  with connect() as db:component=db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()[0]
  r=self.profile(hotspotRunId=HOTSPOT,componentId=component,bufferMeters=500);self.assertLess(r['aoiCoverageFraction'],1)
  zero_geom=self.aoi.difference(self.union).representative_point().buffer(1);zero=self.profile(geometry=self.wgs(zero_geom));self.assertEqual(zero['mapped']['mappedVegetationAreaM2'],0);self.assertEqual(zero['mapped']['mappedVegetationRatio'],0);self.assertIsNone(zero['mapped']['actualVegetationCoverageRatio']);self.assertEqual(zero['lstOnMappedVegetation']['nullReason'],'NO_MAPPED_VEGETATION_SUPPORT')
  missing=next(g.intersection(self.aoi) for v,g in self.ndvi.values() if v is None and g.intersection(self.aoi).area>100);missing=missing.representative_point().buffer(1);unknown=self.profile(geometry=self.wgs(missing));self.assertIsNone(unknown['ndvi']['mean']);self.assertEqual(unknown['ndvi']['nullReason'],'NO_VALID_PUBLISHED_CELL_SUPPORT')
  outside=self.aoi.envelope.buffer(200).difference(self.aoi).representative_point().buffer(1);r=self.profile(geometry=self.wgs(outside));self.assertEqual(r['supportedAreaM2'],0);self.assertIsNone(r['mapped']['mappedVegetationAreaM2']);self.assertIsNone(r['mapped']['mappedVegetationRatio'])
  (OUT/'real-geographic-vegetation.json').write_text(json.dumps(zero,indent=2)+'\n')
 def test_05_screening_explicit_thresholds_unknown_exclusion_and_population(self):
  thresholds=dict(maximumMappedRatio=1,maximumNdvi=1,minimumLstC=-100,minimumPopulation=None);r=self.profile(screening=thresholds);s=r['screening']
  expected={i for i,(v,g) in self.lst.items() if v is not None and i in self.ndvi and self.ndvi[i][0] is not None and g.intersection(self.aoi).area>0}
  self.assertEqual({f['properties']['id'] for f in s['features']['features']},expected);self.assertGreater(s['unknownCount'],0)
  missing=self.profile(opticalRunId=None,screening=thresholds)['screening'];self.assertEqual(missing['candidateCount'],0);self.assertGreater(missing['unknownCount'],0)
  unavailable=self.profile(screening={**thresholds,'minimumPopulation':0})['screening'];self.assertEqual(unavailable['evaluatedCount'],0);self.assertEqual(unavailable['candidateCount'],0)
  pop=self.profile(populationRunId=POPULATION,screening={**thresholds,'minimumPopulation':0});self.assertGreater(pop['screening']['candidateCount'],0);self.assertEqual(pop['populationContext']['populationRunId'],POPULATION);self.assertIsNone(pop['populationContext']['residentialPopulationProxy'])
  original=self.client.post('/population/summaries',json=dict(projectId=PROJECT,aoiVersionId=AOI,populationRunId=POPULATION,thermalRunId=LST,bufferMeters=0,purpose='RESEARCH'));self.assertEqual(original.status_code,200,original.text);distribution={p['thermalCellId']:p for p in original.json()['thermalOverlap']['distribution']}
  for f in pop['screening']['features']['features']:
   p=f['properties'];self.assertAlmostEqual(p['estimatedResidentialPopulation'],distribution[p['id']]['estimatedPopulationOnJointSupport'],places=7);self.assertGreater(p['populationValidAreaM2'],0)
  (OUT/'real-screening-population.json').write_text(json.dumps(pop,indent=2)+'\n')
 def test_06_facility_integration_identical_support_and_existing_population_restrictions(self):
  for radius in [100,300,500]:
   r=self.client.post('/facilities/comparisons',json={**{k:v for k,v in BASE.items() if k!='bufferMeters'},'facilityIds':[self.school],'bufferMeters':radius});self.assertEqual(r.status_code,200,r.text);f=r.json()['items'][0]
   profile=self.profile(objectId=self.school,bufferMeters=radius)
   self.assertAlmostEqual(f['supportedAreaM2'],profile['supportedAreaM2']);self.assertEqual(f['vegetation'],profile['mapped']);self.assertAlmostEqual(f['historicalLandCover']['validClassifiedAreaM2'],profile['historicalLandCover']['validClassifiedAreaM2'],places=5);self.assertAlmostEqual(f['historicalLandCover']['vegetationAreaEstimateM2'],profile['historicalLandCover']['vegetationAreaEstimateM2'],places=5);self.assertAlmostEqual(f['ndvi']['mean'],profile['ndvi']['mean'])
  (OUT/'facility-vegetation-context.json').write_text(json.dumps(r.json(),indent=2)+'\n')
  self.assertEqual(self.client.post('/population/exports',json=dict(projectId=PROJECT,aoiVersionId=AOI,populationRunId=POPULATION,purpose='RESEARCH')).status_code,409)
 def test_07_authorization_source_isolation_and_scientific_release(self):
  self.assertEqual(httpx.post(API+'/gis/vegetation',json=BASE).status_code,401);self.assertEqual(self.client.post('/gis/vegetation',json=BASE,headers={'Authorization':'Bearer '+self.outsider}).status_code,404)
  for k in ['projectId','aoiVersionId','catalogueRunId','thermalRunId','opticalRunId','populationRunId','objectId']:
   self.assertEqual(self.client.post('/gis/vegetation',json={**BASE,k:str(uuid.uuid4())}).status_code,404)
  for purpose in ['RESEARCH_EXPORT','SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']:self.assertEqual(self.client.post('/gis/vegetation',json={**BASE,'purpose':purpose}).status_code,409)
  for thresholds in [{'maximumMappedRatio':-1},{'maximumNdvi':2},{'minimumPopulation':-1},{}]:self.assertEqual(self.client.post('/gis/vegetation',json={**BASE,'screening':thresholds}).status_code,422)
  with connect() as db:synthetic=db.execute("SELECT p.id::text,v.id::text FROM control.project p JOIN control.aoi_version v ON v.project_id=p.id WHERE p.data_mode='SYNTHETIC' LIMIT 1").fetchone()
  self.assertEqual(self.client.post('/gis/vegetation',json={**BASE,'projectId':synthetic[0],'aoiVersionId':synthetic[1]}).status_code,404)
  self.assertEqual(self.client.post('/gis/vegetation',json={**BASE,'bufferMeters':200}).status_code,422)

if __name__=='__main__':unittest.main(verbosity=2)
