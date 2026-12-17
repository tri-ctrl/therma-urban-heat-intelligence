"""Read-only focused production checks for retained pedestrian shading."""
import json
import unittest
import uuid
from pathlib import Path

import httpx
import jsonschema
from shapely.geometry import shape
from shapely.ops import unary_union

from check_database import connect
from check_spatial_context import PROJECT, AOI, CATALOGUE
from check_workspace import API, CONTRACT, token

BASE = dict(projectId=PROJECT, aoiVersionId=AOI, catalogueRunId=CATALOGUE,
            bufferMeters=0, date='2026-12-16', localTime='12:00', timezone='Asia/Dubai',
            purpose='RESEARCH', pedestrianMode=True)
OUT = Path('/evidence')


class PedestrianShadingRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        planner, _ = token('planner')
        cls.outsider, _ = token('outsider')
        cls.client = httpx.Client(base_url=API, timeout=75, headers={'Authorization': 'Bearer ' + planner})
        with connect() as db:
            cls.facilities = dict(db.execute("""
                SELECT DISTINCT ON (category) category, id::text FROM therma.urban_object,
                LATERAL jsonb_array_elements_text(categories) AS value(category)
                WHERE project_id=%s AND run_id=%s AND category IN ('SCHOOL','PARK','HOSPITAL','BUS_STOP')
                ORDER BY category, source_id
            """, (PROJECT, CATALOGUE)).fetchall())

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def simulate(self, **changes):
        response = self.client.post('/gis/shadows', json={**BASE, **changes})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        jsonschema.validate(result, {'$ref': '#/components/schemas/ShadowResult', 'components': CONTRACT['components']})
        return result

    def independently_reproduce(self, result):
        with connect() as db:
            actual = db.execute("""
                WITH request AS (
                    SELECT ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),32640) AS geom
                ), aoi AS (
                    SELECT ST_Transform(geom,32640) AS geom FROM control.aoi_version WHERE id=%s
                ), objects AS (
                    SELECT ST_Transform(geom,32640) AS geom, tags, categories
                    FROM therma.urban_object WHERE project_id=%s AND run_id=%s
                ), footprint AS (
                    SELECT ST_Union(geom) AS geom FROM objects WHERE categories ? 'BUILDING'
                    AND GeometryType(geom) IN ('POLYGON','MULTIPOLYGON')
                ), paths AS (
                    SELECT ST_Intersection(o.geom,r.geom) AS geom, tags
                    FROM objects o CROSS JOIN request r
                    WHERE GeometryType(o.geom) IN ('LINESTRING','MULTILINESTRING')
                    AND (categories ? 'PEDESTRIAN_PATH' OR tags->>'highway'='cycleway' AND tags->>'foot'='designated')
                ), merged AS (
                    SELECT ST_Union(geom) AS mapped, ST_Union(geom) FILTER (
                        WHERE COALESCE(tags->>'bridge','no')='no'
                        AND COALESCE(tags->>'tunnel','no')='no'
                        AND COALESCE(tags->>'covered','no')='no'
                        AND COALESCE(tags->>'layer','0')='0') AS eligible FROM paths
                ), shadow AS (
                    SELECT ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),32640) AS geom
                )
                SELECT ST_Length(mapped), ST_Length(ST_Intersection(mapped,aoi.geom)),
                    ST_Length(ST_Difference(ST_Intersection(eligible,aoi.geom),footprint.geom)),
                    ST_Length(ST_Intersection(ST_Difference(eligible,footprint.geom),shadow.geom))
                    ,ST_Length(ST_Intersection(ST_Difference(eligible,footprint.geom),ST_Buffer(shadow.geom,-0.001)))
                    ,ST_Length(ST_Intersection(ST_Difference(eligible,footprint.geom),ST_Buffer(shadow.geom,0.001)))
                FROM merged,aoi,footprint,shadow
            """, (json.dumps(result['requestedGeometry']), AOI, PROJECT, CATALOGUE,
                  json.dumps(result['shadowLayer']['features'][0]['geometry']))).fetchone()
        for key, value in zip(['mappedLengthM', 'aoiMappedLengthM', 'supportedLengthM'], actual):
            self.assertAlmostEqual(result['pedestrian'][key], value, delta=.025, msg=key)
        # The public shadow layer round-trips through WGS84. A submillimetre shift
        # can move co-located lines to either side of a boundary; independently
        # bound that effect instead of treating the round trip as metric identity.
        shaded = result['pedestrian']['modelledShadedLengthM']
        self.assertTrue(actual[4] - .025 <= shaded <= actual[5] + .025,
                        f'shaded={shaded}, round-tripped={actual[3]}, 1 mm bracket={actual[4:]}')

    def test_a_actual_inventory_solar_spatial_and_bounded_time_comparison(self):
        result = self.simulate(comparePedestrian=True)
        p = result['pedestrian']
        self.assertEqual(result['eligibleObjectCount'], 72)
        self.assertEqual(result['unknownHeightCount'], 114)
        self.assertEqual(p['lengthCrs'], 'EPSG:32640')
        self.assertEqual(p['inventoryCompleteness'], 'UNKNOWN')
        self.assertGreater(p['mappedSegmentCount'], 1000)
        self.assertGreater(p['gradeExcludedSegmentCount'], 0)
        self.assertGreater(p['modelledShadedLengthM'], 0)
        self.assertAlmostEqual(p['mappedLengthM'], p['modelledShadedLengthM'] + p['unresolvedLengthM'], places=6)
        self.independently_reproduce(result)
        self.assertEqual([s['localTime'] for s in p['comparison']], ['09:00', '12:00', '15:00'])
        self.assertEqual([s['timeUtc'][11:16] for s in p['comparison']], ['05:00', '08:00', '11:00'])
        self.assertEqual(len({s['modelledShadedLengthM'] for s in p['comparison']}), 3)
        self.assertEqual(p['comparison'][1]['modelledShadedLengthM'], p['modelledShadedLengthM'])
        original = self.simulate(pedestrianMode=False)
        self.assertEqual(result['solar'], original['solar'])
        self.assertEqual(result['shadowLayer'], original['shadowLayer'])
        self.assertNotIn('pedestrian', original)
        props = [f['properties'] for f in p['infrastructureLayer']['features']]
        self.assertEqual(len({f['sourceId'] for f in props}), p['mappedSegmentCount'])
        self.assertTrue(any(f['classification'] == 'FOOT_DESIGNATED_SHARED_CYCLEWAY' for f in props))
        summary = {k: v for k, v in p.items() if not k.endswith('Layer')}
        (OUT / 'actual-aoi.json').write_text(json.dumps(summary, indent=2) + '\n')

    def test_b_real_facility_types_buffer_and_drawn_polygon(self):
        summary = {}
        for category, size in [('SCHOOL', 300), ('HOSPITAL', 100), ('PARK', 500), ('BUS_STOP', 100)]:
            result = self.simulate(objectId=self.facilities[category], bufferMeters=size)
            p = result['pedestrian']
            self.assertIn(category, result['pedestrianFacility']['categories'])
            self.assertEqual(result['pedestrianFacility']['bufferMeters'], size)
            self.assertLessEqual(result['supportedAreaM2'], result['requestedAreaM2'] + 1e-6)
            self.assertLessEqual(p['supportedLengthM'], p['aoiMappedLengthM'] + 1e-6)
            summary[category] = {k: v for k, v in p.items() if not k.endswith('Layer')}
            if category == 'SCHOOL':
                self.independently_reproduce(result)
                line = max(p['infrastructureLayer']['features'], key=lambda feature: feature['properties']['mappedLengthM'])
                x, y = shape(line['geometry']).interpolate(.5, normalized=True).coords[0]
        ring = [[x-.0005,y-.0005], [x+.0005,y-.0005], [x+.0005,y+.0005], [x-.0005,y+.0005], [x-.0005,y-.0005]]
        polygon = self.simulate(geometry={'type':'Polygon','coordinates':[ring]})
        self.assertGreater(polygon['pedestrian']['mappedLengthM'], 0)
        self.assertLess(polygon['pedestrian']['mappedLengthM'], summary['SCHOOL']['mappedLengthM'])
        (OUT / 'actual-facilities.json').write_text(json.dumps(summary, indent=2) + '\n')

    def test_c_zero_distinguished_from_unsupported(self):
        result = self.simulate()
        p = result['pedestrian']
        ground = unary_union([shape(f['geometry']) for f in result['shadowLayer']['features']])
        eligible = [f for f in p['infrastructureLayer']['features']
                    if f['properties']['supportedLengthM'] > 5 and f['properties']['modelledShadedLengthM'] == 0]
        for f in eligible:
            point = shape(f['geometry']).interpolate(.5, normalized=True)
            if ground.distance(point) > .00015:
                break
        else:
            self.fail('Retained zero-shadow fixture is unavailable')
        x,y = point.coords[0]
        ring = [[x-.00005,y-.00005], [x+.00005,y-.00005], [x+.00005,y+.00005], [x-.00005,y+.00005]]
        area = {'type': 'Polygon', 'coordinates': [ring + [ring[0]]]}
        zero = self.simulate(geometry=area)['pedestrian']
        self.assertEqual(zero['modelledShadedLengthM'], 0)
        self.assertEqual(zero['modelledShadedFraction'], 0)
        night = self.simulate(geometry=area, localTime='00:00')['pedestrian']
        self.assertEqual(night['nullReason'], 'SUN_BELOW_HORIZON')
        self.assertIsNone(night['modelledShadedLengthM'])
        self.assertEqual(night['unresolvedLengthM'], night['mappedLengthM'])

    def test_d_scope_release_and_input_guards(self):
        self.assertEqual(httpx.post(API + '/gis/shadows', json=BASE).status_code, 401)
        self.assertEqual(self.client.post('/gis/shadows', json=BASE, headers={'Authorization':'Bearer '+self.outsider}).status_code, 404)
        for key in ['projectId', 'aoiVersionId', 'catalogueRunId']:
            self.assertEqual(self.client.post('/gis/shadows', json={**BASE,key:str(uuid.uuid4())}).status_code, 404)
        with connect() as db:
            synthetic = db.execute("SELECT p.id::text,v.id::text FROM control.project p JOIN control.aoi_version v ON v.project_id=p.id WHERE p.data_mode='SYNTHETIC' LIMIT 1").fetchone()
            path = db.execute("SELECT id::text FROM therma.urban_object WHERE project_id=%s AND run_id=%s AND categories ? 'PEDESTRIAN_PATH' LIMIT 1", (PROJECT, CATALOGUE)).fetchone()[0]
        self.assertEqual(self.client.post('/gis/shadows', json={**BASE,'projectId':synthetic[0],'aoiVersionId':synthetic[1]}).status_code, 404)
        for change in [{'comparePedestrian': True, 'pedestrianMode': False}, {'bufferMeters': 100},
                       {'objectId': path, 'bufferMeters': 100},
                       {'geometry': {'type': 'Point', 'coordinates': [54.4, 24.5]}}]:
            self.assertEqual(self.client.post('/gis/shadows', json={**BASE, **change}).status_code, 422)
        for purpose in ['RESEARCH_EXPORT','SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']:
            self.assertEqual(self.client.post('/gis/shadows', json={**BASE,'purpose':purpose}).status_code, 409)
        result = self.simulate()
        self.assertFalse(result['exportAllowed'])
        self.assertEqual(result['independentValidation'], 'NOT_PERFORMED')
        self.assertEqual(result['comparabilityStatus'], 'DRAFT')
        self.assertIn('ODbL', ' '.join(result['limitations']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
