"""Read-only TH-019 acceptance: actual mapped objects, spatial support and fail-closed release."""
import json
import os
import unittest
import uuid
import httpx
from check_workspace import API, token
from check_database import connect
from check_hotspots import schema
from check_spatial_context import PROJECT, AOI, HOTSPOT, CATALOGUE
from check_heat_profile import LST, VEGETATION


class RecommendationPrivacy(unittest.TestCase):
    def test_anonymous_denied(self):
        self.assertEqual(httpx.get(API + '/hotspots/' + 'a' * 64 + '/recommendations').status_code, 401)


@unittest.skipUnless(os.environ.get('THERMA_REAL_RECOMMENDATIONS') == '1', 'Requires retained approved publications')
class RecommendationReal(unittest.TestCase):
    def test_scoped_object_screening_matches_geometry_rules_and_preserves_missing_evidence(self):
        planner, _ = token('planner'); outsider, _ = token('outsider')
        with connect() as db:
            components = [r[0] for r in db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id', (HOTSPOT,))]
        with httpx.Client(timeout=45, headers={'Authorization': 'Bearer ' + planner}) as c:
            for component in components:
                params = dict(projectId=PROJECT, aoiVersionId=AOI, hotspotRunId=HOTSPOT, catalogueRunId=CATALOGUE, lstRunId=LST, vegetationRunId=VEGETATION)
                url = API + '/hotspots/' + component + '/recommendations'
                for buffer in (0, 100, 300, 500):
                    response = c.get(url, params={**params, 'bufferMeters': buffer, 'limit': 2})
                    self.assertEqual(response.status_code, 200, response.text)
                    result = response.json(); schema(result, 'RecommendationScreening')
                    profile = c.get(API + '/heat-profiles', params={**params, 'componentId': component, 'bufferMeters': buffer}).json()
                    self.assertEqual(result['sourceProfile'], profile); self.assertEqual(result['product'], profile['product'])
                    self.assertFalse(result['authoritativeRecommendation']); self.assertFalse(result['product']['operationalUse'])
                    self.assertEqual(result['product']['state'], 'EXPLORATORY')
                    self.assertIn('NOT_ESTABLISHED', json.dumps(result['product']))
                    config = result['ruleSet']['configuration']; self.assertEqual(config['reviewStatus'], 'PENDING')
                    categories = [r['objectCategory'] for r in config['rules']]
                    with connect() as db:
                        rows = db.execute("""
                            SELECT o.id,o.source_id,o.categories,ST_AsGeoJSON(o.geom)::jsonb,
                              ST_Area(ST_CollectionExtract(ST_Intersection(ST_Transform(o.geom,32640),r.g),3)),
                              CASE WHEN ST_Dimension(o.geom)=1 THEN ST_Length(ST_CollectionExtract(ST_Intersection(ST_Transform(o.geom,32640),r.g),2)) ELSE 0 END
                            FROM therma.urban_object o CROSS JOIN (
                              SELECT ST_Intersection(CASE WHEN %s=0 THEN h.geom ELSE ST_Buffer(h.geom,%s) END,ST_Transform(a.geom,32640)) g
                              FROM therma.hotspot_component h JOIN control.aoi_version a ON a.id=%s WHERE h.run_id=%s AND h.component_id=%s
                            ) r WHERE o.project_id=%s AND o.run_id=%s AND ST_Intersects(o.geom,ST_Transform(r.g,4326))
                              AND EXISTS (SELECT 1 FROM jsonb_array_elements_text(o.categories) cat WHERE cat=ANY(%s)) ORDER BY o.id LIMIT 3
                            """, (buffer, buffer, AOI, HOTSPOT, component, PROJECT, CATALOGUE, categories)).fetchall()
                    expected = {(str(row[0]), rule['id']): row for row in rows[:2] for rule in config['rules'] if rule['objectCategory'] in row[2]}
                    self.assertEqual({(x['sourceObject']['id'], x['ruleId']) for x in result['candidates']}, set(expected))
                    self.assertEqual(result['nextCursor'], str(rows[1][0]) if len(rows) > 2 else None)
                    for candidate in result['candidates']:
                        source = candidate['sourceObject']; row = expected[(source['id'], candidate['ruleId'])]
                        self.assertEqual(source['sourceId'], row[1]); self.assertEqual(source['geometry'], row[3])
                        self.assertAlmostEqual(source['clippedAreaM2'], row[4], places=6); self.assertAlmostEqual(source['clippedLengthM'], row[5], places=6)
                        self.assertEqual(len(candidate['requiredChecks']), 5)
                        for check in candidate['requiredChecks']:
                            self.assertIsNone(check['value']); self.assertEqual(check['status'], 'UNKNOWN'); self.assertTrue(check['nullReason']); self.assertTrue(check['requiredSource'])
                        for name in ('feasibility', 'waterAssumption', 'maintenanceAssumption', 'temperatureReduction'):
                            self.assertIsNone(candidate[name]['value']); self.assertTrue(candidate[name]['nullReason'])
                    if result['nextCursor']:
                        nxt = c.get(url, params={**params, 'bufferMeters': buffer, 'limit': 2, 'cursor': result['nextCursor']}).json()
                        self.assertTrue(all(x['sourceObject']['id'] > result['nextCursor'] for x in nxt['candidates']))
                selected = c.get(url, params={**params, 'ruleIds': 'PATH_CANOPY'}).json()
                self.assertEqual(selected['ruleSet']['selectedRuleIds'], ['PATH_CANOPY'])
                self.assertTrue(all(x['ruleId'] == 'PATH_CANOPY' for x in selected['candidates']))
                for bad in ({'ruleSetVersion': '9'}, {'ruleIds': 'FORGED'}, {'limit': 101}, {'bufferMeters': 1}, {'cursor': 'bad'}):
                    self.assertEqual(c.get(url, params={**params, **bad}).status_code, 400)
                for purpose in ('SCIENTIFIC_RELEASE', 'OPERATIONAL_RELEASE'):
                    self.assertEqual(c.get(url, params={**params, 'purpose': purpose}).status_code, 409)
                self.assertEqual(c.get(url, params=params, headers={'Authorization': 'Bearer ' + outsider}).status_code, 404)
                for bad in ({'aoiVersionId': str(uuid.uuid4())}, {'vegetationRunId': LST}, {'projectId': str(uuid.uuid4())}):
                    self.assertEqual(c.get(url, params={**params, **bad}).status_code, 404)
                forged = c.get(url, params={**params, 'feasibility': True, 'reviewStatus': 'APPROVED'}).json()
                self.assertFalse(forged['authoritativeRecommendation'])
                self.assertTrue(all(x['feasibility']['value'] is None for x in forged['candidates']))

if __name__ == '__main__':
    unittest.main(verbosity=2)
