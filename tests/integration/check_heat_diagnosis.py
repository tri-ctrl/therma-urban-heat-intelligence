"""Read-only TH-016 acceptance; all evidence comes from retained publications."""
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


class DiagnosisPrivacy(unittest.TestCase):
    def test_anonymous_denied(self):
        self.assertEqual(httpx.get(API + '/heat-diagnoses').status_code, 401)


@unittest.skipUnless(os.environ.get('THERMA_REAL_DIAGNOSIS') == '1', 'Requires retained real approved publications')
class DiagnosisReal(unittest.TestCase):
    def test_all_components_preserve_exact_profiles_association_limits_and_scope(self):
        planner, _ = token('planner')
        outsider, _ = token('outsider')
        with connect() as db:
            components = [r[0] for r in db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id', (HOTSPOT,))]
        self.assertEqual(len(components), 3)
        with httpx.Client(timeout=30, headers={'Authorization':'Bearer ' + planner}) as c:
            for component in components:
                params = dict(projectId=PROJECT, aoiVersionId=AOI, hotspotRunId=HOTSPOT, catalogueRunId=CATALOGUE,
                              componentId=component, lstRunId=LST, vegetationRunId=VEGETATION)
                response = c.get(API + '/heat-diagnoses', params=params)
                self.assertEqual(response.status_code, 200, response.text)
                result = response.json(); schema(result, 'HeatDiagnosis')
                profile = c.get(API + '/heat-profiles', params=params).json()
                self.assertEqual(result['sourceProfile'], profile)
                self.assertEqual(result['product'], profile['product'])
                self.assertEqual(result['publicationStatus'], 'RESEARCH_ONLY')
                self.assertFalse(result['causalInferenceEnabled'])
                self.assertEqual(result['product']['state'], 'EXPLORATORY')
                self.assertEqual(result['product']['independentValidation'], 'NOT_PERFORMED')
                self.assertFalse(result['product']['operationalUse'])
                self.assertIn('NOT_ESTABLISHED', json.dumps(result['product']))
                for finding in result['findings']:
                    source = profile[finding['kind']]
                    self.assertEqual(finding['sourceEvidence'], source)
                    self.assertEqual(finding['value'], source['areaWeightedMean'])
                    self.assertEqual(finding['nullReason'], source['nullReason'])
                mapped = result['mappedContextAssociation']
                self.assertEqual(mapped['mappedObjectCount'], profile['context']['objectCount'])
                self.assertEqual(mapped['sourceEvidence'], profile['context'])
                self.assertEqual(mapped['method'], 'SPATIAL_COOCCURRENCE')
                self.assertEqual(mapped['sourceCompleteness'], 'UNKNOWN')
                self.assertIsNone(result['vegetationHeatAssociation']['coefficient'])
                self.assertEqual(result['vegetationHeatAssociation']['nullReason'], 'PAIRED_INFERENCE_DISABLED')
                for key in ('maeC', 'rmseC', 'biasC', 'medianBaselineMaeC'):
                    self.assertIsNone(result['predictiveModel'][key])
                for purpose in ('SCIENTIFIC_RELEASE', 'OPERATIONAL_RELEASE'):
                    self.assertEqual(c.get(API + '/heat-diagnoses', params={**params, 'purpose':purpose}).status_code, 409)
                forged = c.get(API + '/heat-diagnoses', params={**params, 'pairedInferenceEnabled':'true', 'state':'INDEPENDENTLY_VALIDATED', 'purpose':'RESEARCH_EXPORT'})
                self.assertEqual(forged.status_code, 200)
                self.assertEqual(forged.json()['product']['state'], 'EXPLORATORY')
                self.assertIsNone(forged.json()['vegetationHeatAssociation']['coefficient'])
                self.assertEqual(c.get(API + '/heat-diagnoses', params=params, headers={'Authorization':'Bearer ' + outsider}).status_code, 404)
                for changes, status in [({'aoiVersionId':str(uuid.uuid4())},404), ({'lstRunId':VEGETATION},404),
                                        ({'componentId':'a'*64},404), ({'bufferMeters':101},400), ({'purpose':'VALIDATED'},400)]:
                    self.assertEqual(c.get(API + '/heat-diagnoses', params={**params, **changes}).status_code, status)


if __name__ == '__main__':
    unittest.main(verbosity=2)
