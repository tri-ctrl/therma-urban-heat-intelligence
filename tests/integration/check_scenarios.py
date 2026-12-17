"""TH-020: persisted user proposals copy actual mapped footprints; no invented scientific input."""
import copy
import hashlib
import json
import os
import unittest
import uuid
from datetime import datetime, timezone, timedelta
import httpx
from check_workspace import API, token
from check_database import connect
from check_hotspots import schema
from check_spatial_context import PROJECT, AOI, HOTSPOT, CATALOGUE
from check_heat_profile import LST, VEGETATION


class ScenarioPrivacy(unittest.TestCase):
    def test_anonymous_and_global_reviewer_denied(self):
        self.assertEqual(httpx.post(API + '/scenarios', json={}).status_code, 401)
        reviewer, _ = token('reviewer')
        headers = {'Authorization': 'Bearer ' + reviewer}
        self.assertEqual(httpx.post(API + '/scenarios', json={}, headers=headers).status_code, 403)

    def test_synthetic_projected_overlap_union_does_not_double_count(self):
        with connect() as db:
            areas = db.execute("""
                WITH g AS (SELECT ST_GeomFromText('POLYGON((0 0,10 0,10 10,0 10,0 0))',32640) a,
                  ST_GeomFromText('POLYGON((5 5,15 5,15 15,5 15,5 5))',32640) b)
                SELECT ST_Area(ST_Intersection(a,b)),ST_Area(ST_UnaryUnion(ST_Collect(a,b))),ST_Area(ST_Difference(b,a)) FROM g
                """).fetchone()
            self.assertEqual(areas, (25,175,75))


@unittest.skipUnless(os.environ.get('THERMA_REAL_SCENARIOS') == '1', 'Requires retained approved publications')
class ScenarioReal(unittest.TestCase):
    def test_immutable_approved_scope_geometry_edit_versions_explicit_run_and_missing_inputs(self):
        planner, _ = token('planner'); outsider, _ = token('outsider'); reviewer, _ = token('reviewer')
        with connect() as db:
            component, object_id = db.execute("""
                SELECT h.component_id,o.id FROM therma.hotspot_component h JOIN therma.urban_object o
                ON ST_DWithin(h.geom,ST_Transform(o.geom,32640),500)
                JOIN control.aoi_version a ON a.id=%s
                WHERE h.run_id=%s AND o.run_id=%s AND o.categories @> '["BUILDING"]'::jsonb
                  AND ST_GeometryType(o.geom) IN ('ST_Polygon','ST_MultiPolygon') AND ST_CoveredBy(o.geom,a.geom)
                ORDER BY h.component_id,o.id LIMIT 1
                """, (AOI, HOTSPOT, CATALOGUE)).fetchone()
            jobs_before = db.execute('SELECT count(*) FROM control.job').fetchone()[0]
        selection = dict(projectId=PROJECT, aoiVersionId=AOI, hotspotRunId=HOTSPOT, catalogueRunId=CATALOGUE,
                         componentId=component, lstRunId=LST, vegetationRunId=VEGETATION, bufferMeters=500)
        with httpx.Client(timeout=45, headers={'Authorization': 'Bearer ' + planner}) as c:
            q = {k: v for k, v in selection.items() if k != 'componentId'}
            response = c.get(API + '/hotspots/' + component + '/recommendations', params={**q, 'objectId': str(object_id), 'ruleIds': 'ROOF_MATERIAL'})
            self.assertEqual(response.status_code, 200, response.text)
            screening = response.json(); self.assertEqual(len(screening['candidates']), 1)
            candidate = screening['candidates'][0]
            parameters = {k: None for k in ('matureHeightM','crownDiameterM','seasonalTransmissivity','growthHorizonYears','irrigationLitresPerDay','assumedCostAed','costDate','costSource','timeUtc','costQuantity','unitCostAed','costUnit')}
            request = dict(selection=selection, objectId=str(object_id), ruleId='ROOF_MATERIAL', ruleSetVersion='1.0.0',
                           proposalGeometry=candidate['sourceObject']['geometry'], parameters=parameters, predecessorVersionId=None)
            # A concurrent audit FK check must not block the scenario's project serialization.
            with connect() as audit_guard:
                audit_guard.execute('SELECT id FROM control.project WHERE id=%s FOR KEY SHARE',(PROJECT,))
                response = c.post(API + '/scenarios', json=request)
                audit_guard.rollback()
            self.assertEqual(response.status_code, 201, response.text)
            first = response.json(); schema(first, 'ScenarioVersion')
            self.assertEqual(first['definition']['proposalGeometry'], request['proposalGeometry'])
            self.assertEqual(first['definition']['parameters'], parameters)
            self.assertEqual(first['sourceEvidence']['candidate'], candidate)
            self.assertEqual(first['sourceEvidence']['profile'], screening['sourceProfile'])
            self.assertEqual(first['product'], screening['product'])
            self.assertEqual(first['status'], 'PROPOSAL_ONLY'); self.assertEqual(first['version'], 1)
            comparison_response = c.get(API + '/scenarios/' + first['id'] + '/comparison', params={'projectId':PROJECT})
            self.assertEqual(comparison_response.status_code,200,comparison_response.text)
            comparison = comparison_response.json(); schema(comparison,'ScenarioComparison')
            self.assertEqual(comparison['sourceScenario'],first); self.assertEqual(comparison['product'],first['product'])
            g = comparison['geometry']
            for key in ('baselineAreaM2','proposalAreaM2','overlapAreaM2','unionAreaM2'):
                self.assertAlmostEqual(g[key],first['proposalAreaM2'],places=6)
            self.assertEqual(g['addedFootprintM2'],0)
            self.assertIsNone(comparison['cost']['value']); self.assertEqual(len(comparison['cost']['missingInputs']),5)
            self.assertIsNone(comparison['shadeBenefit']['value']); self.assertIsNone(comparison['temperatureReduction']['value'])
            missing_time = c.post(API + '/scenarios/' + first['id'] + '/simulate', params={'projectId':PROJECT})
            self.assertEqual(missing_time.status_code, 200, missing_time.text)
            schema(missing_time.json(), 'ScenarioAvailability')
            self.assertIsNone(missing_time.json()['solarPosition'])
            self.assertEqual(missing_time.json()['solarNullReason'], 'SCENARIO_TIME_UNAVAILABLE')
            with connect() as db:
                self.assertEqual(jobs_before, db.execute('SELECT count(*) FROM control.job').fetchone()[0])
                self.assertAlmostEqual(first['proposalAreaM2'], db.execute('SELECT ST_Area(ST_Transform(geom,32640)) FROM therma.urban_object WHERE run_id=%s AND id=%s', (CATALOGUE, object_id)).fetchone()[0], places=6)
            modified = copy.deepcopy(request); modified['predecessorVersionId'] = first['id']
            # Reuse an actual source timestamp as an explicit scenario-time assumption; no forcing is invented.
            actual_time = screening['sourceProfile']['thermal']['sourceAcquiredAt']
            modified['parameters']['timeUtc'] = datetime.fromisoformat(actual_time.replace('Z', '+00:00')).astimezone(timezone(timedelta(hours=4))).isoformat()
            response = c.post(API + '/scenarios', json=modified); self.assertEqual(response.status_code, 201, response.text)
            second = response.json(); schema(second, 'ScenarioVersion')
            self.assertEqual(second['version'], 2); self.assertEqual(second['scenarioId'], first['scenarioId'])
            self.assertEqual(second['definition']['parameters']['timeUtc'], actual_time)
            self.assertEqual(c.get(API + '/scenarios/' + first['id'], params={'projectId': PROJECT}).json(), first)
            self.assertEqual(c.post(API + '/scenarios', json=modified).status_code, 409)
            for mutation in ({'proposalGeometry': {'type':'Polygon','coordinates':[[[-179,0],[-178,0],[-178,1],[-179,0]]]}},
                             {'objectId': str(uuid.uuid4())}, {'ruleId': 'PATH_CANOPY'}):
                self.assertEqual(c.post(API + '/scenarios', json={**request, **mutation}).status_code, 422)
            invalid = copy.deepcopy(request); invalid['parameters']['matureHeightM'] = 0
            self.assertEqual(c.post(API + '/scenarios', json=invalid).status_code, 422)
            self.assertEqual(c.post(API + '/scenarios', json={**request, 'product': {'state':'INDEPENDENTLY_VALIDATED'}}).status_code, 400)
            path = API + '/scenarios/' + second['id']
            execution = c.post(path + '/simulate', params={'projectId': PROJECT})
            self.assertEqual(execution.status_code, 200, execution.text); result = execution.json(); schema(result, 'ScenarioAvailability')
            self.assertEqual(result['status'], 'UNAVAILABLE'); self.assertIsNone(result['jobId'])
            self.assertIsNone(result['shadow']['value']); self.assertIsNone(result['temperatureReduction']['value'])
            self.assertEqual(result['product'], first['product'])
            report_request=dict(selection=selection,scenarioVersionIds=[first['id'],second['id']],purpose='RESEARCH_EXPORT')
            report_response=c.post(API+'/reports',json=report_request);self.assertEqual(report_response.status_code,200,report_response.text)
            report=report_response.json();schema(report,'ResearchReport');raw=report['contentJson'].encode()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),report['contentSha256']);self.assertEqual(len(raw),report['contentBytes'])
            document=json.loads(raw);self.assertEqual(document['dataMode'],'REAL');self.assertEqual(document['exportClass'],'RESEARCH_ONLY')
            self.assertEqual(document['profile']['thermal'],first['sourceEvidence']['profile']['thermal']);self.assertEqual(document['profile']['product'],first['product'])
            self.assertIsNone(document['impact']['impactDeltaK']['value']);self.assertEqual(document['validation']['independentValidation'],'NOT_PERFORMED')
            self.assertEqual(len(document['priorityScreening']['sourceComparisons']),2)
            for purpose in ('SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE'):
                self.assertEqual(c.post(API+'/reports',json={**report_request,'purpose':purpose}).status_code,409)
            self.assertEqual(c.post(API+'/reports',json=report_request,headers={'Authorization':'Bearer '+outsider}).status_code,404)
            self.assertEqual(c.post(API+'/reports',json={**report_request,'force':True}).status_code,400)
            impact_request=dict(selection=selection,beforeRunId=None,afterRunId=None,controlComponentId=None,purpose='RESEARCH')
            impact_response=c.post(API+'/impact/evaluate',json=impact_request)
            self.assertEqual(impact_response.status_code,200,impact_response.text);impact=impact_response.json();schema(impact,'ImpactAvailability')
            self.assertEqual(impact['status'],'NOT_EVALUATED');self.assertIsNone(impact['impactDeltaK']['value']);self.assertIsNone(impact['jobId'])
            self.assertIsNone(impact['uncertainty']['lowerK']);self.assertIsNone(impact['uncertainty']['upperK']);self.assertEqual(impact['sourceProfile'],screening['sourceProfile'])
            with connect() as db:
                control_id,control_geometry=db.execute('SELECT component_id,ST_AsGeoJSON(ST_Transform(geom,4326))::jsonb FROM therma.hotspot_component WHERE run_id=%s AND component_id<>%s ORDER BY component_id LIMIT 1',(HOTSPOT,component)).fetchone()
            selected=c.post(API+'/impact/evaluate',json={**impact_request,'beforeRunId':LST,'controlComponentId':control_id})
            self.assertEqual(selected.status_code,200,selected.text);schema(selected.json(),'ImpactAvailability')
            self.assertEqual(selected.json()['controlCandidate']['geometry'],control_geometry)
            self.assertEqual(selected.json()['controlCandidate']['approvalStatus'],'NOT_REVIEWED')
            self.assertEqual(selected.json()['beforeObservation']['sourceAcquiredAt'],actual_time)
            self.assertIsNone(selected.json()['impactDeltaK']['value'])
            for mutation in ({'controlComponentId':component},{'beforeRunId':LST,'afterRunId':LST}):
                self.assertEqual(c.post(API+'/impact/evaluate',json={**impact_request,**mutation}).status_code,422)
            self.assertEqual(c.post(API+'/impact/evaluate',json={**impact_request,'controlApproved':True}).status_code,400)
            self.assertEqual(c.post(API+'/impact/evaluate',json={**impact_request,'beforeRunId':str(uuid.uuid4())}).status_code,404)
            self.assertEqual(c.post(API+'/impact/evaluate',json=impact_request,headers={'Authorization':'Bearer '+outsider}).status_code,404)
            self.assertEqual(c.post(API+'/impact/evaluate',json={**impact_request,'purpose':'OPERATIONAL_RELEASE'}).status_code,409)
            priority_request = dict(projectId=PROJECT,scenarioVersionIds=[first['id'],second['id']],weights={'heat':.4,'exposure':.35,'feasibility':.25},purpose='RESEARCH')
            priority_response = c.post(API+'/priorities/evaluate',json=priority_request)
            self.assertEqual(priority_response.status_code,200,priority_response.text)
            priority=priority_response.json();schema(priority,'PriorityEvaluation')
            self.assertEqual(priority['product'],first['product']);self.assertEqual(len(priority['sourceComparisons']),2)
            for row in priority['candidates']:
                self.assertEqual(row['status'],'UNRANKED');self.assertIsNone(row['score']);self.assertIsNone(row['rank'])
                self.assertIsNone(row['metrics']['exposure']);self.assertIsNone(row['metrics']['feasibility'])
                self.assertEqual(row['missingInputs'],['EXPOSURE_UNAVAILABLE','FEASIBILITY_UNAVAILABLE'])
            self.assertEqual(c.post(API+'/priorities/evaluate',json={**priority_request,'scenarioVersionIds':[first['id'],first['id']]}).status_code,422)
            self.assertEqual(c.post(API+'/priorities/evaluate',json={**priority_request,'weights':{'heat':1,'exposure':1,'feasibility':1}}).status_code,422)
            self.assertEqual(c.post(API+'/priorities/evaluate',json={**priority_request,'metrics':{'exposure':1}}).status_code,400)
            self.assertEqual(c.post(API+'/priorities/evaluate',json=priority_request,headers={'Authorization':'Bearer '+outsider}).status_code,404)
            self.assertEqual(c.post(API+'/priorities/evaluate',json={**priority_request,'purpose':'SCIENTIFIC_RELEASE'}).status_code,409)
            self.assertIsNone(result['shadeHours']['value'])
            self.assertEqual(result['shadowAlgorithmVersion'], '1.0.0')
            self.assertFalse(any('IMPLEMENTATION_PENDING' in reason for reason in result['missingInputs']))
            self.assertTrue(result['requiredSources'])
            solar = result['solarPosition']; self.assertEqual(solar['timeUtc'], actual_time)
            self.assertEqual(solar['evidenceClass'], 'MODELLED'); self.assertEqual(solar['library'], 'pvlib 0.13.1')
            self.assertTrue(-90 <= solar['elevationDegrees'] <= 90 and 0 <= solar['azimuthDegrees'] < 360)
            with connect() as db:
                latitude,longitude = db.execute('SELECT ST_Y(ST_PointOnSurface(proposal_geom)),ST_X(ST_PointOnSurface(proposal_geom)) FROM therma.scenario_version WHERE id=%s',(second['id'],)).fetchone()
                self.assertEqual((solar['latitude'],solar['longitude']), (latitude,longitude))
                self.assertEqual(jobs_before, db.execute('SELECT count(*) FROM control.job').fetchone()[0])
            for purpose in ('SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE'):
                self.assertEqual(c.get(path + '/comparison',params={'projectId':PROJECT,'purpose':purpose}).status_code,409)
                self.assertEqual(c.get(path, params={'projectId':PROJECT,'purpose':purpose}).status_code, 409)
                self.assertEqual(c.post(path + '/simulate', params={'projectId':PROJECT,'purpose':purpose}).status_code, 409)
            self.assertEqual(c.get(path, params={'projectId': PROJECT}, headers={'Authorization':'Bearer '+outsider}).status_code, 404)
            self.assertEqual(c.get(path + '/comparison', params={'projectId': PROJECT}, headers={'Authorization':'Bearer '+outsider}).status_code, 404)
            self.assertEqual(c.post(path + '/simulate', params={'projectId':PROJECT}, headers={'Authorization':'Bearer '+reviewer}).status_code, 403)
            self.assertEqual(c.get(path, params={'projectId':str(uuid.uuid4())}).status_code, 404)
            self.assertEqual(c.post(API + '/scenarios', json=request, headers={'Authorization':'Bearer '+outsider}).status_code, 404)

if __name__ == '__main__':
    unittest.main(verbosity=2)
