"""Read-only targeted facility comparison checks on retained authorized publications."""
import json, math, unittest, uuid
from pathlib import Path
import httpx, jsonschema
from check_workspace import API, token, CONTRACT
from check_database import connect
from check_spatial_context import PROJECT, AOI, CATALOGUE
from check_heat_profile import LST, VEGETATION

POPULATION = '8b831675-c538-4243-b846-70c45c151681'
BASE = dict(projectId=PROJECT, aoiVersionId=AOI, catalogueRunId=CATALOGUE,
            thermalRunId=LST, opticalRunId=VEGETATION, populationRunId=POPULATION,
            bufferMeters=300, purpose='RESEARCH')
OUT = Path('/evidence')

class FacilityComparisonRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        planner, _ = token('planner'); cls.outsider, _ = token('outsider')
        cls.client = httpx.Client(base_url=API, timeout=120, headers={'Authorization': 'Bearer ' + planner})
        with connect() as db:
            cls.ids = [r[0] for r in db.execute("SELECT id::text FROM therma.urban_object WHERE project_id=%s AND run_id=%s AND categories ? 'SCHOOL' ORDER BY id LIMIT 3", (PROJECT, CATALOGUE))]
        assert len(cls.ids) >= 2, 'Retained real school inventory required; never synthesized'
    @classmethod
    def tearDownClass(cls): cls.client.close()
    def compare(self, **patch):
        response = self.client.post('/facilities/comparisons', json={**BASE, 'facilityIds': self.ids, **patch})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        jsonschema.validate(result, {'$ref': '#/components/schemas/FacilityComparison', 'components': CONTRACT['components']})
        return result
    def test_01_discovery_search_category_and_geographic_filter(self):
        params = dict(projectId=PROJECT, aoiVersionId=AOI, runId=CATALOGUE, kind='urban', category='SCHOOL', withinStudy='true', limit=25)
        response = self.client.get('/gis/features', params=params); self.assertEqual(response.status_code, 200, response.text)
        items = response.json()['items']; self.assertGreaterEqual(len(items), 2)
        named = next(i for i in items if i['tags'].get('name'))
        search = self.client.get('/gis/features', params={**params, 'search': named['tags']['name']})
        self.assertEqual(search.status_code, 200); self.assertIn(named['id'], [i['id'] for i in search.json()['items']])
        self.assertTrue(all('SCHOOL' in i['categories'] for i in items))
        empty = self.client.get('/gis/features', params={**params, 'bounds': '54.38,24.48,54.381,24.481'})
        self.assertEqual(empty.status_code, 200); self.assertEqual(empty.json()['items'], [])
        self.assertEqual(self.client.get('/gis/features', params={**params, 'bounds': 'NaN,24,55,25'}).status_code, 400)
    def test_02_shared_support_existing_population_and_overlap(self):
        result = self.compare()
        self.assertEqual(result['parameters']['bufferMeters'], 300); self.assertEqual(result['parameters']['thermalRunId'], LST)
        self.assertEqual([i['facility']['id'] for i in result['items']], self.ids)
        self.assertEqual(result['dataMode'], 'REAL'); self.assertFalse(result['exportAllowed'])
        self.assertEqual(result['comparabilityStatus'], 'DRAFT'); self.assertEqual(result['independentValidation'], 'NOT_PERFORMED')
        for row in result['items']:
            self.assertEqual(row['bufferMeters'], 300); self.assertEqual(row['facility']['catalogueRunId'], CATALOGUE)
            self.assertEqual(len(row['facility']['source_sha256']), 64)
            self.assertLessEqual(row['supportedAreaM2'], row['requestedAreaM2'] + 1e-6)
            for metric in ('lst', 'ndvi'):
                self.assertTrue(0 <= row[metric]['validCoverageFraction'] <= 1)
                if row[metric]['mean'] is not None:
                    self.assertLessEqual(row[metric]['minimum'], row[metric]['mean'] + 1e-9)
                    self.assertGreaterEqual(row[metric]['maximum'], row[metric]['mean'] - 1e-9)
            population = row['population']
            self.assertGreaterEqual(population['validCoverageFraction'], 0)
            if population['validCoverageFraction'] == 0: self.assertIsNone(population['estimatedPopulationOnValidSupport'])
            if row['aoiCoverageFraction'] < 1 - 1e-9: self.assertIsNone(population['residentialPopulationProxy'])
            original = self.client.post('/population/summaries', json={**BASE, 'objectId': row['facility']['id'], 'opticalRunId': None})
            self.assertEqual(original.status_code, 200, original.text)
            for key in ('estimatedPopulationOnValidSupport', 'densityPerKm2ValidSupport', 'validCoverageFraction', 'residentialPopulationProxy'):
                self.assertEqual(population[key], original.json()[key])
        self.assertTrue(result['overlaps'], 'Retained selected school buffers overlap; do not invent independent totals')
        self.assertTrue(all(p['requestedOverlapAreaM2'] > 0 and p['supportedOverlapAreaM2'] >= 0 for p in result['overlaps']))
        self.assertNotIn('populationTotal', result)
        (OUT / 'real-comparison-300m.json').write_text(json.dumps(result, indent=2) + '\n')
    def test_03_radius_and_missing_sources_remain_explicit(self):
        result = self.compare(bufferMeters=100, thermalRunId=None, opticalRunId=None, populationRunId=None)
        for row in result['items']:
            self.assertEqual(row['bufferMeters'], 100)
            for key in ('lst', 'ndvi', 'population'):
                self.assertEqual(row[key]['status'], 'UNAVAILABLE'); self.assertEqual(row[key]['nullReason'], 'MISSING_SOURCE')
        larger = self.compare(bufferMeters=500, facilityIds=self.ids[:1], thermalRunId=None, opticalRunId=None, populationRunId=None)
        self.assertGreater(larger['items'][0]['requestedAreaM2'], result['items'][0]['requestedAreaM2'])
    def test_04_validation_authorization_and_data_mode(self):
        body = {**BASE, 'facilityIds': self.ids}
        for patch in ({'facilityIds': []}, {'facilityIds': [self.ids[0]] * 2}, {'facilityIds': [str(uuid.uuid4()) for _ in range(6)]}, {'bufferMeters': 0}, {'bufferMeters': 200}):
            self.assertEqual(self.client.post('/facilities/comparisons', json={**body, **patch}).status_code, 422)
        self.assertEqual(httpx.post(API + '/facilities/comparisons', json=body).status_code, 401)
        self.assertEqual(self.client.post('/facilities/comparisons', json=body, headers={'Authorization': 'Bearer ' + self.outsider}).status_code, 404)
        for patch in ({'aoiVersionId': str(uuid.uuid4())}, {'catalogueRunId': str(uuid.uuid4())}, {'facilityIds': [str(uuid.uuid4())]}, {'thermalRunId': str(uuid.uuid4())}):
            self.assertEqual(self.client.post('/facilities/comparisons', json={**body, **patch}).status_code, 404)
        with connect() as db:
            synthetic = db.execute("SELECT p.id::text,v.id::text FROM control.project p JOIN control.aoi_version v ON v.project_id=p.id WHERE p.data_mode='SYNTHETIC' LIMIT 1").fetchone()
        self.assertIsNotNone(synthetic)
        self.assertEqual(self.client.post('/facilities/comparisons', json={**body, 'projectId': synthetic[0], 'aoiVersionId': synthetic[1]}).status_code, 404)
    def test_05_restricted_outputs_and_metadata_only_exports(self):
        for purpose in ('RESEARCH_EXPORT', 'SCIENTIFIC_RELEASE', 'OPERATIONAL_RELEASE'):
            self.assertEqual(self.client.post('/facilities/comparisons', json={**BASE, 'facilityIds': self.ids, 'purpose': purpose}).status_code, 409)
        self.assertEqual(self.client.post('/population/exports', json=BASE).status_code, 409)
        response = self.client.post('/gis/exports', json={'projectId': PROJECT, 'aoiVersionId': AOI, 'thermalRunId': LST, 'populationRunId': POPULATION, 'basemapId': 'offline-light', 'includeGeometry': False, 'purpose': 'RESEARCH_EXPORT'})
        self.assertEqual(response.status_code, 200, response.text); content = json.loads(response.json()['contentJson'])
        self.assertFalse(content['mapSnapshotAllowed'])
        self.assertNotIn('estimatedPopulationOnValidSupport', response.json()['contentJson'])
        self.assertNotIn('facilityComparison', content)

if __name__ == '__main__': unittest.main(verbosity=2)
