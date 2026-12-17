"""Focused authorized production checks. Retained geometries anchor the spatial probes."""
import json
import os
import unittest
from pathlib import Path
import uuid

import httpx
import jsonschema

from check_database import connect
from check_spatial_context import PROJECT, AOI, CATALOGUE
from check_workspace import API, CONTRACT, token

BASE = dict(projectId=PROJECT, aoiVersionId=AOI, catalogueRunId=CATALOGUE,
            interventionType='SHADE_STRUCTURE', purpose='RESEARCH')
OUT = Path('/evidence')


class InterventionRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.planner, _ = token('planner')
        cls.outsider, _ = token('outsider')
        cls.reviewer, _ = token('reviewer')
        cls.client = httpx.Client(base_url=API, timeout=45, headers={'Authorization': 'Bearer ' + cls.planner})
        with connect() as db:
            building, boundary, segment = db.execute("""
                WITH a AS (SELECT geom FROM control.aoi_version WHERE id=%s),
                b AS (
                    SELECT ST_PointOnSurface(o.geom) p FROM therma.urban_object o CROSS JOIN a
                    WHERE o.project_id=%s AND o.run_id=%s AND categories ? 'BUILDING'
                        AND ST_Dimension(o.geom)=2 AND ST_Contains(a.geom,ST_Buffer(o.geom,0.0002))
                    ORDER BY source_id LIMIT 1
                ), edge AS (SELECT ST_PointN(ST_ExteriorRing(ST_GeometryN(geom,1)),5) p FROM a),
                segment AS (
                    SELECT o.id FROM therma.urban_object o CROSS JOIN a
                    WHERE o.project_id=%s AND o.run_id=%s AND categories ? 'PEDESTRIAN_PATH'
                      AND GeometryType(o.geom)='LINESTRING' AND ST_Length(ST_Transform(o.geom,32640))>25
                      AND ST_Contains(a.geom,ST_Buffer(o.geom,0.0002)) ORDER BY source_id LIMIT 1
                )
                SELECT (SELECT ST_AsGeoJSON(ST_Envelope(ST_Buffer(p,0.00012)),15) FROM b),
                       (SELECT ST_AsGeoJSON(ST_Envelope(ST_Buffer(p,0.00025)),15) FROM edge),
                       (SELECT id::text FROM segment)
                """, (AOI, PROJECT, CATALOGUE, PROJECT, CATALOGUE)).fetchone()
        cls.building, cls.boundary, cls.segment = json.loads(building), json.loads(boundary), segment

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def post(self, path, payload, status=200, headers=None):
        response = self.client.post(path, json=payload, headers=headers)
        self.assertEqual(response.status_code, status, response.text[:700])
        return response.json()

    def screen(self, geometry=None, **options):
        result = self.post('/scenarios/screening', dict(BASE, proposalGeometry=geometry, **options))
        self.validate('InterventionScreening', result)
        return result

    def validate(self, schema, result):
        jsonschema.validate(result, {'$ref': '#/components/schemas/'+schema, 'components': CONTRACT['components']})

    def test_geometry_metric_intersection_and_aoi_clipping(self):
        result = self.screen(self.building)
        building = next(item for item in result['constraints'] if item['kind']=='BUILDINGS')
        self.assertEqual(building['status'], 'CONFLICT_DETECTED')
        self.assertTrue(building['displayedIntersectionSourceIds'])
        with connect() as db:
            measurement = db.execute("""
                WITH p AS (SELECT ST_Transform(ST_GeomFromGeoJSON(%s),32640) g),
                a AS (SELECT ST_Transform(geom,32640) g FROM control.aoi_version WHERE id=%s)
                SELECT ST_Area(ST_Union(ST_Intersection(ST_Transform(o.geom,32640),ST_Intersection(p.g,a.g))))
                FROM p,a,therma.urban_object o WHERE o.project_id=%s AND o.run_id=%s
                AND o.categories ? 'BUILDING' AND ST_Dimension(o.geom)=2
                AND ST_Intersects(o.geom,ST_Transform(p.g,4326))
                """, (json.dumps(self.building), AOI, PROJECT, CATALOGUE)).fetchone()[0]
        self.assertAlmostEqual(building['overlapAreaM2'], measurement, places=5)
        clipped = self.screen(self.boundary)
        self.assertGreater(clipped['aoiCoverageFraction'], 0)
        self.assertLess(clipped['aoiCoverageFraction'], 1)
        self.assertFalse(clipped['coveredByStudy'])
        self.assertGreater(clipped['constraints'][0]['overlapAreaM2'], 0)
        self.assertTrue(clipped['overlays']['STUDY_BOUNDARY'])
        with connect() as db:
            exact = db.execute("""
                SELECT ST_Area(ST_Intersection(ST_Transform(ST_GeomFromGeoJSON(%s),32640),ST_Transform(geom,32640)))
                FROM control.aoi_version WHERE id=%s
                """, (json.dumps(self.boundary),AOI)).fetchone()[0]
        self.assertAlmostEqual(clipped['supportedAreaM2'],exact,places=5)
        invalid = dict(type='Polygon', coordinates=[self.building['coordinates'][0][:-1]])
        self.post('/scenarios/screening', dict(BASE, proposalGeometry=invalid), 422)
        ring = self.building['coordinates'][0]
        bow = dict(type='Polygon', coordinates=[[ring[i] for i in [0, 2, 1, 3, 0]]])
        self.post('/scenarios/screening', dict(BASE, proposalGeometry=bow), 422)
        OUT.joinpath('retained-probes.json').write_text(json.dumps(dict(building=self.building, boundary=self.boundary, segment=self.segment)))

    def test_segment_intervention_semantics_and_missing_inventory(self):
        origin = dict(segmentId=self.segment, widthMeters=4)
        with connect() as db:
            vegetation = db.execute("""
                SELECT ST_AsGeoJSON(ST_Envelope(ST_Buffer(ST_PointOnSurface(o.geom),0.00010)),15)
                FROM therma.urban_object o JOIN control.aoi_version a ON a.id=%s
                WHERE o.project_id=%s AND o.run_id=%s AND ST_Dimension(o.geom)=2
                  AND (tags->>'natural' IN ('wood','scrub','grassland','heath')
                    OR tags->>'landuse' IN ('forest','grass','meadow','orchard','vineyard','plant_nursery'))
                  AND ST_Contains(a.geom,ST_Buffer(o.geom,0.0002))
                LIMIT 1
                """,(AOI,PROJECT,CATALOGUE)).fetchone()
        result = self.screen(origin=origin)
        self.assertEqual(result['origin']['segmentId'], self.segment)
        self.assertGreater(result['origin']['mappedLengthM'], 25)
        self.assertGreater(result['requestedAreaM2'], 100)
        self.assertGreater(result['nearbyContext']['pedestrianLengthM'], 0)
        self.assertEqual(next(c for c in result['constraints'] if c['kind']=='VEGETATION')['status'], 'NOT_EVALUATED')
        self.assertIsNotNone(vegetation, 'A retained polygon is needed to verify vegetation semantics')
        tree = self.screen(json.loads(vegetation[0]), interventionType='TREE_PLANTING')
        cool = self.screen(json.loads(vegetation[0]), interventionType='COOL_SURFACE')
        self.assertEqual(next(c for c in tree['constraints'] if c['kind']=='VEGETATION')['status'], 'CONFLICT_DETECTED')
        self.assertEqual(next(c for c in cool['constraints'] if c['kind']=='TRANSPORT')['status'], 'NOT_EVALUATED')
        missing = self.screen(result['proposalGeometry'],catalogueRunId=None,interventionType='TREE_PLANTING')
        self.assertIsNone(missing['source'])
        self.assertIsNone(missing['nearbyContext'])
        self.assertEqual(next(c for c in missing['constraints'] if c['kind']=='BUILDINGS')['status'], 'INSUFFICIENT_EVIDENCE')
        self.assertIsNone(next(c for c in missing['constraints'] if c['kind']=='BUILDINGS')['hitCount'])

    def test_scope_authorization_and_release_guards(self):
        payload = dict(BASE, proposalGeometry=self.building)
        self.assertEqual(httpx.post(API+'/scenarios/screening',json=payload).status_code,401)
        self.post('/scenarios/screening',payload,404,{'Authorization':'Bearer '+self.outsider})
        self.post('/scenarios/screening',dict(payload,aoiVersionId=str(uuid.uuid4())),404)
        self.post('/scenarios/screening',dict(payload,catalogueRunId=str(uuid.uuid4())),404)
        self.post('/scenarios/screening',dict(payload,purpose='SCIENTIFIC_RELEASE'),409)
        with connect() as db:
            synthetic = db.execute("""
                SELECT p.id,v.id FROM control.project p JOIN control.aoi_version v ON v.project_id=p.id
                JOIN control.aoi a ON a.id=v.aoi_id
                WHERE p.data_mode='SYNTHETIC' AND NOT a.archived ORDER BY v.id
                """).fetchall()
        self.assertTrue(synthetic)
        for project,aoi in synthetic[:3]:
            self.post('/scenarios/screening',dict(payload,projectId=str(project),aoiVersionId=str(aoi),catalogueRunId=None),404)

    @unittest.skipUnless(os.environ.get('THERMA_IF_VERSION_EVIDENCE'), 'Run after the browser has saved the authorized candidate')
    def test_shared_immutable_versions_and_export(self):
        ids=json.loads(OUT.joinpath('saved-versions.json').read_text())
        first, second = [self.client.get(f'/scenarios/{item}',params={'projectId':PROJECT}).json() for item in ids]
        for row in (first,second):
            self.validate('ScenarioVersion',row)
            self.assertEqual(row['definition']['interventionType'],'SHADE_STRUCTURE')
            self.assertEqual(row['publicationStatus'],'RESEARCH_ONLY')
        self.assertEqual(first['scenarioId'],second['scenarioId'])
        self.assertEqual(first['id'],second['predecessorVersionId'])
        self.assertEqual(second['version'],2)
        self.assertNotEqual(first['definition']['proposalGeometry'],second['definition']['proposalGeometry'])
        extension = dict(second['definition'],predecessorVersionId=first['id'])
        self.post('/scenarios',extension,409)
        self.post('/scenarios',dict(extension,predecessorVersionId=second['id'],interventionType='COOL_SURFACE'),409)
        self.post('/scenarios',extension,403,{'Authorization':'Bearer '+self.reviewer})
        self.assertEqual(self.client.get(f'/scenarios/{second["id"]}',params={'projectId':PROJECT,'purpose':'RESEARCH_EXPORT'}).status_code,409)
        self.post('/gis/exports',dict(projectId=PROJECT,aoiVersionId=AOI,catalogueRunId=CATALOGUE,
                  proposalVersionId=second['id'],includeGeometry=True,purpose='RESEARCH_EXPORT'),409)
        self.assertEqual(self.client.post(f'/scenarios/{second["id"]}/simulate',params={'projectId':PROJECT}).status_code,409)
        population = self.client.get('/population/datasets',params=dict(projectId=PROJECT,aoiVersionId=AOI))
        population.raise_for_status()
        run = population.json()['items'][0]['runId']
        self.post('/population/exports',dict(projectId=PROJECT,aoiVersionId=AOI,populationRunId=run,purpose='RESEARCH_EXPORT'),409)
        metadata = self.client.get('/population/exports/metadata',params=dict(projectId=PROJECT,aoiVersionId=AOI,runId=run))
        metadata.raise_for_status()
        data = json.loads(metadata.json()['contentJson'])
        self.assertIn('METADATA_ONLY',data['exportScope'])
        self.assertNotIn('estimatedPopulationOnValidSupport',data)
        self.assertNotIn('residentialPopulationProxy',data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
