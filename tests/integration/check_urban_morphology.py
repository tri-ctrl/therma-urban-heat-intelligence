"""Targeted read-only morphology checks on retained publications; no data generation or jobs."""
import json, math, re, unittest, uuid
from pathlib import Path
import httpx, jsonschema, mapbox_vector_tile
from shapely.geometry import shape, box
from shapely.ops import unary_union
from check_workspace import API, token, CONTRACT
from check_database import connect
from check_spatial_context import PROJECT, AOI, CATALOGUE, HOTSPOT
from check_heat_profile import LST, VEGETATION

BASE = dict(projectId=PROJECT, aoiVersionId=AOI, catalogueRunId=CATALOGUE, bufferMeters=0,
            thermalRunId=LST, opticalRunId=VEGETATION, purpose='RESEARCH')
OUT = Path('/evidence')

class UrbanMorphologyRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        planner,_=token('planner');cls.outsider,_=token('outsider')
        cls.client=httpx.Client(base_url=API,timeout=90,headers={'Authorization':'Bearer '+planner})
        with connect() as db:
            cls.aoi=shape(json.loads(db.execute('SELECT ST_AsGeoJSON(ST_Transform(geom,6933),15) FROM control.aoi_version WHERE id=%s',(AOI,)).fetchone()[0]))
            rows=db.execute("SELECT id::text,source_id,tags,ST_AsGeoJSON(ST_Transform(geom,6933),15),ST_AsGeoJSON(geom,15) FROM therma.urban_object WHERE project_id=%s AND run_id=%s AND categories ? 'BUILDING' AND ST_Dimension(geom)=2 ORDER BY id",(PROJECT,CATALOGUE)).fetchall()
        cls.rows=[dict(id=r[0],source_id=r[1],tags=r[2],metric=shape(json.loads(r[3])),geometry=json.loads(r[4])) for r in rows]
        cls.union=unary_union([r['metric'].intersection(cls.aoi) for r in cls.rows])
        assert len(rows)==192,'Requires retained real footprints, never synthesized'
    @classmethod
    def tearDownClass(cls):cls.client.close()
    def summary(self,**patch):
        response=self.client.post('/gis/morphology',json={**BASE,**patch});self.assertEqual(response.status_code,200,response.text)
        result=response.json();jsonschema.validate(result,{'$ref':'#/components/schemas/MorphologyResult','components':CONTRACT['components']});return result
    def test_01_independent_equal_area_union_count_overlap_and_heights(self):
        r=self.summary();s=r['statistics']
        self.assertEqual(s['mappedBuildingCount'],192);self.assertIsNone(s['totalBuildingCount']);self.assertEqual(s['inventoryCompleteness'],'UNKNOWN')
        self.assertAlmostEqual(r['supportedAreaM2'],self.aoi.area,places=5)
        self.assertAlmostEqual(s['footprintUnionAreaM2'],self.union.area,places=5)
        self.assertAlmostEqual(s['builtUpRatio'],self.union.area/self.aoi.area,places=12)
        self.assertAlmostEqual(s['buildingDensityPerKm2'],192e6/self.aoi.area,places=10)
        summed=sum(row['metric'].intersection(self.aoi).area for row in self.rows)
        self.assertAlmostEqual(s['overlapRemovedAreaM2'],summed-self.union.area,places=5);self.assertGreater(s['overlapRemovedAreaM2'],36000)
        known=[row for row in self.rows if 'height' in row['tags']]
        heights=[float(row['tags']['height'].removesuffix(' m')) for row in known]
        self.assertEqual(s['knownHeightCount'],78);self.assertEqual(s['unknownHeightCount'],114);self.assertEqual(s['levelsAvailableCount'],87);self.assertEqual(s['extrudableCount'],72)
        self.assertEqual(s['heightMinimumM'],min(heights));self.assertEqual(s['heightMaximumM'],max(heights));self.assertAlmostEqual(s['heightMeanM'],sum(heights)/len(heights))
        self.assertAlmostEqual(s['heightFootprintCoverageFraction'],unary_union([row['metric'].intersection(self.aoi) for row in known]).area/self.union.area)
        self.assertEqual(sum(b['count'] for b in r['heightDistribution']),192)
        self.assertEqual(r['comparabilityStatus'],'DRAFT');self.assertEqual(r['independentValidation'],'NOT_PERFORMED');self.assertFalse(r['exportAllowed'])
        (OUT/'real-aoi-morphology.json').write_text(json.dumps(r,indent=2)+'\n')
    def test_02_density_cells_have_independent_area_and_intersection_counts(self):
        r=self.summary(thermalRunId=None,opticalRunId=None);cells=r['densityGrid']['features'];self.assertLessEqual(len(cells),1600)
        with connect() as db:
            metric=[shape(json.loads(db.execute('SELECT ST_AsGeoJSON(ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),6933),15)',(json.dumps(f['geometry']),)).fetchone()[0])) for f in cells]
        self.assertAlmostEqual(sum(f['properties']['supportedAreaM2'] for f in cells),self.aoi.area,places=5)
        # 9-decimal display geometry is generalized only at submillimetre coordinate precision.
        for index in range(0,len(cells),max(1,len(cells)//12)):
            f,g=cells[index],metric[index];p=f['properties'];expected=sum(row['metric'].intersection(g).area>0.001 for row in self.rows)
            self.assertEqual(p['count'],expected);self.assertAlmostEqual(p['density'],p['count']*1e6/p['supportedAreaM2'],places=10)
        self.assertEqual(r['descriptiveContext']['lst']['region']['nullReason'],'MISSING_SOURCE')
    def test_03_building_inspection_stable_identity_units_unknown_levels_and_base(self):
        allrows=[];cursor=''
        while True:
            response=self.client.get('/gis/features',params=dict(projectId=PROJECT,aoiVersionId=AOI,runId=CATALOGUE,kind='building',withinStudy='true',limit=100,cursor=cursor));self.assertEqual(response.status_code,200,response.text)
            page=response.json();allrows.extend(page['items']);cursor=page['nextCursor']
            if not cursor:break
        self.assertEqual(len(allrows),192);byid={r['id']:r for r in allrows};self.assertEqual(len(byid),192)
        for original in self.rows:
            row=byid[original['id']];tags=original['tags'];kind,identifier=original['source_id'].split(':')[1:]
            self.assertEqual(row['id'],str(uuid.uuid5(uuid.NAMESPACE_URL,f'https://www.openstreetmap.org/{kind}/{identifier}')))
            self.assertAlmostEqual(row['footprint_area_m2'],original['metric'].area,places=5)
            self.assertEqual(len(row['source_sha256']),64)
            if 'height' in tags:
                self.assertEqual(row['height_m'],float(tags['height'].removesuffix(' m')));self.assertEqual(row['height_class'],'EXPLICIT_SOURCE_HEIGHT')
                if float(tags.get('building:min_level','0'))>0 and 'min_height' not in tags:
                    self.assertFalse(row['extrudable']);self.assertEqual(row['extrusion_null_reason'],'EXPLICIT_BASE_HEIGHT_REQUIRED')
                else:
                    self.assertTrue(row['extrudable']);self.assertEqual(row['base_m'],float(tags.get('min_height','0')))
            else:
                self.assertIsNone(row['height_m']);self.assertFalse(row['extrudable']);self.assertEqual(row['height_class'],'UNKNOWN')
                if 'building:levels' in tags:self.assertEqual(row['height_null_reason'],'HEIGHT_UNKNOWN_LEVELS_NOT_CONVERTED')
        self.assertTrue(any(row['tags'].get('height')=='15 m' and row['height_m']==15 for row in allrows))
        (OUT/'building-height-inspection.json').write_text(json.dumps(allrows,indent=2)+'\n')
    def test_04_mvt_uses_same_heights_bases_and_stable_selection(self):
        row=next(r for r in self.rows if r['tags'].get('height')=='15 m');pt=shape(row['geometry']).representative_point();z=17
        x=int((pt.x+180)/360*2**z);y=int((1-math.asinh(math.tan(math.radians(pt.y)))/math.pi)/2*2**z)
        response=self.client.get(f'/gis/tiles/building/{z}/{x}/{y}',params=dict(projectId=PROJECT,aoiVersionId=AOI,runId=CATALOGUE));self.assertEqual(response.status_code,200,response.text)
        features=mapbox_vector_tile.decode(response.content)['features']['features'];found=next(f['properties'] for f in features if f['properties']['id']==row['id'])
        self.assertEqual(found['height_m'],15);self.assertEqual(found['base_m'],0);self.assertTrue(found['extrudable'])
        for f in features:
            p=f['properties']
            if p.get('extrudable'):self.assertGreater(p['height_m'],p['base_m'])
            if 'height_m' not in p:self.assertFalse(p['extrudable'])
        (OUT/'building-mvt-properties.json').write_text(json.dumps([f['properties'] for f in features],indent=2)+'\n')
    def test_05_selected_polygon_object_and_hotspot_context_keep_support_explicit(self):
        row=self.rows[0];g=shape(row['geometry']).envelope
        r=self.summary(geometry=g.__geo_interface__,thermalRunId=None,opticalRunId=None)
        self.assertGreaterEqual(r['statistics']['mappedBuildingCount'],1);self.assertLessEqual(r['statistics']['builtUpRatio'],1)
        object_result=self.summary(objectId=row['id'],bufferMeters=300,thermalRunId=None,opticalRunId=None)
        self.assertGreater(object_result['requestedAreaM2'],row['metric'].area)
        with connect() as db:component=db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()[0]
        context=self.summary(hotspotRunId=HOTSPOT,componentId=component,bufferMeters=500,thermalRunId=None,opticalRunId=None)
        self.assertTrue(0<context['aoiCoverageFraction']<=1);self.assertGreaterEqual(context['statistics']['footprintUnionAreaM2'],0)
        # A retained unbuilt map location is a mapped zero, never proof of absence.
        point=self.aoi.difference(self.union).representative_point();small=point.buffer(1)
        with connect() as db:empty=json.loads(db.execute('SELECT ST_AsGeoJSON(ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(%s),6933),4326),15)',(json.dumps(small.__geo_interface__),)).fetchone()[0])
        zero=self.summary(geometry=empty,opticalRunId=None)
        self.assertEqual(zero['descriptiveContext']['lst']['mappedFootprints']['nullReason'],'NO_MAPPED_FOOTPRINT_SUPPORT');self.assertEqual(zero['statistics']['mappedBuildingCount'],0);self.assertIsNone(zero['statistics']['totalBuildingCount']);self.assertEqual(zero['nullReason'],'NO_MAPPED_FOOTPRINTS_IN_INCOMPLETE_INVENTORY')
        (OUT/'real-context-morphology.json').write_text(json.dumps(context,indent=2)+'\n')
    def test_06_descriptive_thermal_context_matches_independent_published_cells(self):
        r=self.summary()
        with connect() as db:
            for key,run in [('lst',LST),('ndvi',VEGETATION)]:
                cells=[(value,shape(json.loads(g))) for value,g in db.execute('SELECT value,ST_AsGeoJSON(ST_Transform(geom,6933),15) FROM therma.tile_cell WHERE project_id=%s AND run_id=%s',(PROJECT,run)) if value is not None]
                for label,support in [('region',self.aoi),('mappedFootprints',self.union)]:
                    values=[(v,g.intersection(support).area) for v,g in cells];area=sum(a for _,a in values);expected=sum(v*a for v,a in values)/area
                    metric=r['descriptiveContext'][key][label];self.assertAlmostEqual(metric['mean'],expected,places=7);self.assertAlmostEqual(metric['validCoverageFraction'],area/support.area,places=7)
                self.assertTrue(r['sources'][key]['summary']['sourceAcquiredAt'].startswith('2023-'));self.assertEqual(len(r['sources'][key]['manifestSha256']),64)
        self.assertTrue(r['sources']['buildings']['summary']['snapshotAt'].startswith('2026-'))
    def test_07_authorization_isolation_geometry_and_restricted_purposes(self):
        self.assertEqual(httpx.post(API+'/gis/morphology',json=BASE).status_code,401)
        self.assertEqual(self.client.post('/gis/morphology',json=BASE,headers={'Authorization':'Bearer '+self.outsider}).status_code,404)
        for patch in [dict(aoiVersionId=str(uuid.uuid4())),dict(catalogueRunId=str(uuid.uuid4())),dict(thermalRunId=str(uuid.uuid4())),dict(objectId=str(uuid.uuid4()))]:
            self.assertEqual(self.client.post('/gis/morphology',json={**BASE,**patch}).status_code,404)
        for purpose in ['RESEARCH_EXPORT','SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']:
            self.assertEqual(self.client.post('/gis/morphology',json={**BASE,'purpose':purpose}).status_code,409)
        with connect() as db:synthetic=db.execute("SELECT p.id::text,v.id::text FROM control.project p JOIN control.aoi_version v ON v.project_id=p.id WHERE p.data_mode='SYNTHETIC' LIMIT 1").fetchone()
        self.assertIsNotNone(synthetic);self.assertEqual(self.client.post('/gis/morphology',json={**BASE,'projectId':synthetic[0],'aoiVersionId':synthetic[1]}).status_code,404)
        invalids=[dict(bufferMeters=200),dict(geometry={'type':'Point','coordinates':[54.4,24.4]}),dict(geometry=box(54,24,55,25).__geo_interface__),dict(geometry=box(54.4,24.4,54.41,24.41).__geo_interface__,objectId=self.rows[0]['id'])]
        for patch in invalids:self.assertEqual(self.client.post('/gis/morphology',json={**BASE,**patch}).status_code,422)
        for kind in ['building']:
            self.assertEqual(self.client.get('/gis/features',params=dict(projectId=PROJECT,aoiVersionId=AOI,runId=CATALOGUE,kind=kind),headers={'Authorization':'Bearer '+self.outsider}).status_code,404)


    def test_08_optional_population_adapter_keeps_coverage_and_source_restrictions(self):
        run='8b831675-c538-4243-b846-70c45c151681'
        result=self.summary(populationRunId=run,thermalRunId=None,opticalRunId=None)
        pop=result['populationContext'];self.assertIsNotNone(pop)
        self.assertEqual(pop['populationRunId'],run);self.assertEqual(result['sources']['population']['runId'],run)
        self.assertGreater(pop['estimatedPopulationOnValidSupport'],0)
        self.assertIsNone(pop['residentialPopulationProxy']);self.assertLess(pop['validCoverageFraction'],1)
        self.assertEqual(pop['populationAreaCrs'],'EPSG:6933');self.assertFalse(result['exportAllowed'])
        self.assertEqual(self.client.post('/gis/morphology',json={**BASE,'populationRunId':str(uuid.uuid4())}).status_code,404)
        self.assertEqual(self.client.post('/gis/morphology',json={**BASE,'populationRunId':run,'purpose':'RESEARCH_EXPORT'}).status_code,409)
        with connect() as db:component=db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()[0]
        restricted=self.summary(populationRunId=run,hotspotRunId=HOTSPOT,componentId=component,bufferMeters=100,thermalRunId=None,opticalRunId=None)
        self.assertIsNone(restricted['populationContext']);self.assertEqual(restricted['populationContextNullReason'],'PERSISTENCE_POPULATION_CONTEXT_RESTRICTED')
        (OUT/'optional-population-adapter.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':unittest.main(verbosity=2)
