"""TH-015 read-only acceptance from retained successful sources."""
import json
import os
import unittest
import uuid
import httpx
from check_workspace import API, token
from check_database import connect
from check_hotspots import schema
from check_spatial_context import PROJECT, AOI, HOTSPOT, CATALOGUE
LST='9a3eb735-150b-4eeb-b19a-a2949d63266b'
VEGETATION='3108ed3c-64b2-44ed-9ba6-ba0f1b7f70de'

class ProfilePrivacy(unittest.TestCase):
    def test_anonymous_denied(self):self.assertEqual(httpx.get(API+'/heat-profiles').status_code,401)

@unittest.skipUnless(os.environ.get('THERMA_REAL_PROFILE')=='1','Requires retained approved publications; never synthesized')
class ProfileReal(unittest.TestCase):
    def test_all_selected_components_match_original_cells_dates_and_lineage(self):
        planner,_=token('planner')
        with connect() as db:
            components=db.execute('SELECT component_id,cell_ids,area_m2 FROM therma.hotspot_component WHERE run_id=%s',(HOTSPOT,)).fetchall()
            thermal={cell:value for cell,value in db.execute('SELECT cell_id,value FROM therma.tile_cell WHERE run_id=%s',(LST,))}
            ndvi={cell:value for cell,value in db.execute('SELECT cell_id,value FROM therma.tile_cell WHERE run_id=%s',(VEGETATION,))}
            cover={cell:fractions for cell,fractions in db.execute('SELECT cell_id,class_fractions FROM therma.vegetation_context_cell WHERE run_id=%s',(VEGETATION,))}
        with httpx.Client(timeout=30,headers={'Authorization':'Bearer '+planner}) as c:
            for component,cells,area in components:
                params=dict(projectId=PROJECT,aoiVersionId=AOI,hotspotRunId=HOTSPOT,catalogueRunId=CATALOGUE,componentId=component,lstRunId=LST,vegetationRunId=VEGETATION)
                r=c.get(API+'/heat-profiles',params=params);self.assertEqual(r.status_code,200,r.text);profile=r.json();schema(profile,'HeatProfile')
                self.assertEqual(profile['componentId'],component);self.assertEqual(profile['persistence']['cellCount'],len(cells))
                for key,source,date in [('thermal',thermal,'2023-09-24T06:46:36.654178Z'),('vegetation',ndvi,'2023-09-30T07:02:46.869000Z')]:
                    values=[source[cell] for cell in cells if source[cell] is not None]
                    self.assertEqual(profile[key]['sourceAcquiredAt'],date)
                    self.assertEqual(profile[key]['matchedCells'],len(cells));self.assertEqual(profile[key]['validCells'],len(values))
                    self.assertAlmostEqual(profile[key]['areaWeightedMean'],sum(values)/len(values),places=8)
                    self.assertAlmostEqual(profile[key]['validAreaFraction'],len(values)*10000/area,places=9)
                land=profile['historicalLandCover'];self.assertIsNone(land['canopyFraction']);self.assertFalse(land['sourceMetadata']['historicalAlignment'])
                self.assertEqual(land['sourceMetadata']['sourceVintage'],2021)
                for cls in land['classes']:
                    expected=sum(float(cover[cell].get(cls['classCode'],0))*10000 for cell in cells if cover[cell] is not None)
                    self.assertAlmostEqual(cls['areaM2'],expected,places=6)
                self.assertFalse(profile['pairedInferenceEnabled']);self.assertEqual(profile['product']['state'],'EXPLORATORY')
                self.assertFalse(profile['product']['operationalUse']);self.assertEqual(profile['product']['independentValidation'],'NOT_PERFORMED')
                self.assertIn('NOT_ESTABLISHED',json.dumps(profile['product']))
                self.assertEqual({p['runId'] for p in profile['product']['provenance']},{HOTSPOT,CATALOGUE,LST,VEGETATION})
                for p in profile['product']['provenance']:
                    self.assertEqual(p['sourceSummary'],c.get(API+'/runs/'+p['runId']+'/manifest').json()['result']['summary'])
                for purpose in ['SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']:
                    self.assertEqual(c.get(API+'/heat-profiles',params={**params,'purpose':purpose}).status_code,409)
                self.assertEqual(c.get(API+'/heat-profiles',params={**params,'vegetationRunId':LST}).status_code,404)
                outsider,_=token('outsider')
                self.assertEqual(c.get(API+'/heat-profiles',params=params,headers={'Authorization':'Bearer '+outsider}).status_code,404)
                self.assertEqual(c.get(API+'/heat-profiles',params={**params,'aoiVersionId':str(uuid.uuid4())}).status_code,404)
if __name__=='__main__':unittest.main(verbosity=2)
