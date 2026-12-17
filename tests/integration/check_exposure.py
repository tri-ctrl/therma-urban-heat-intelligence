"""Read-only real facility indicators; no population data or occupancy fabricated."""
import json
import os
import unittest
import uuid
import httpx
from shapely.geometry import shape
from check_workspace import API, token
from check_database import connect
from check_hotspots import schema
from check_spatial_context import PROJECT, AOI, HOTSPOT, CATALOGUE
from check_heat_profile import LST, VEGETATION


class ExposurePrivacy(unittest.TestCase):
    def test_anonymous_denied(self):
        self.assertEqual(httpx.get(API + '/exposure-summaries').status_code,401)


@unittest.skipUnless(os.environ.get('THERMA_REAL_EXPOSURE') == '1','Requires retained real publications; no population execution')
class ExposureReal(unittest.TestCase):
    def test_all_facility_counts_match_independent_clipped_source_geometry(self):
        planner,_=token('planner')
        with connect() as db:
            objects=[(source,cats,shape(json.loads(geom))) for source,cats,geom in db.execute(
                'SELECT source_id,categories,ST_AsGeoJSON(ST_Transform(geom,32640),15) FROM therma.urban_object WHERE run_id=%s',(CATALOGUE,))]
            components=[(key,shape(json.loads(geom))) for key,geom in db.execute(
                'SELECT component_id,ST_AsGeoJSON(geom,15) FROM therma.hotspot_component WHERE run_id=%s',(HOTSPOT,))]
            aoi=shape(json.loads(db.execute('SELECT ST_AsGeoJSON(ST_Transform(geom,32640),15) FROM control.aoi_version WHERE id=%s',(AOI,)).fetchone()[0]))
        with httpx.Client(timeout=30,headers={'Authorization':'Bearer '+planner}) as c:
            for component,geom in components:
                for radius in (0,100,300,500):
                    params=dict(projectId=PROJECT,aoiVersionId=AOI,hotspotRunId=HOTSPOT,catalogueRunId=CATALOGUE,
                        componentId=component,lstRunId=LST,vegetationRunId=VEGETATION,bufferMeters=radius)
                    response=c.get(API+'/exposure-summaries',params=params)
                    self.assertEqual(response.status_code,200,response.text)
                    result=response.json();schema(result,'ExposureSummary')
                    covered=(geom.buffer(radius,quad_segs=8) if radius else geom).intersection(aoi)
                    for indicator in result['facilityIndicators']:
                        actual={source for source,cats,g in objects if indicator['category'] in cats and g.intersects(covered)}
                        self.assertEqual(indicator['mappedObjectCount'],len(actual))
                    self.assertIsNone(result['residentialPopulationProxy']['value'])
                    self.assertEqual(result['residentialPopulationProxy']['nullReason'],'LICENSED_DATED_POPULATION_COUNT_GRID_UNAVAILABLE')
                    self.assertIsNone(result['occupancy']['value']);self.assertIsNone(result['personHours']['value'])
                    self.assertEqual(result['product']['state'],'EXPLORATORY');self.assertFalse(result['product']['operationalUse'])
                    self.assertEqual(result['product']['independentValidation'],'NOT_PERFORMED')
                    self.assertEqual(result['contextEvidence'],result['sourceProfile']['context'])
                    for source in result['product']['provenance']:
                        self.assertEqual(source['sourceSummary'],c.get(API+'/runs/'+source['runId']+'/manifest').json()['result']['summary'])
            for purpose in ('SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE'):
                self.assertEqual(c.get(API+'/exposure-summaries',params={**params,'purpose':purpose}).status_code,409)
            outsider,_=token('outsider')
            self.assertEqual(c.get(API+'/exposure-summaries',params=params,headers={'Authorization':'Bearer '+outsider}).status_code,404)
            self.assertEqual(c.get(API+'/exposure-summaries',params={**params,'aoiVersionId':str(uuid.uuid4())}).status_code,404)
            forged=c.get(API+'/exposure-summaries',params={**params,'populationCount':100,'state':'INDEPENDENTLY_VALIDATED'})
            self.assertEqual(forged.status_code,200);self.assertIsNone(forged.json()['residentialPopulationProxy']['value'])
            self.assertEqual(forged.json()['product']['state'],'EXPLORATORY')


if __name__ == '__main__':unittest.main(verbosity=2)
