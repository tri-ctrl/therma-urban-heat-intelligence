"""Read-only authorized GIS inventory/regression against retained real sources."""
import json,os,unittest
import httpx
from check_workspace import API,token
from check_spatial_context import PROJECT,AOI
from check_database import connect
from check_hotspots import schema
class StudyPrivacy(unittest.TestCase):
    def test_anonymous_denied(self): self.assertEqual(httpx.get(API+'/study/snapshot',params={'projectId':PROJECT,'aoiVersionId':AOI}).status_code,401)
@unittest.skipUnless(os.environ.get('THERMA_REAL_GIS')=='1','Retained approved REAL publications required')
class RetainedGIS(unittest.TestCase):
    def test_authorized_snapshot_and_actual_dates(self):
        jwt,_=token('planner')
        with httpx.Client(timeout=20,headers={'Authorization':'Bearer '+jwt}) as c:
            r=c.get(API+'/study/snapshot',params={'projectId':PROJECT,'aoiVersionId':AOI});self.assertEqual(r.status_code,200,r.text)
            d=r.json();schema(d,'StudySnapshot');self.assertEqual(len(d['thermal']),5)
            self.assertEqual({t['summary']['sourceAcquiredAt'][:4] for t in d['thermal']},{'2023'})
            self.assertEqual(d['independentValidation'],'NOT_PERFORMED');self.assertIsNone(d['scientificallyAcceptedObservationCount']);self.assertEqual(d['comparabilityStatus'],'DRAFT')
            self.assertEqual(d['catalogues'][0]['summary']['objectCount'],5048)
            with connect() as db:
                rows=db.execute("SELECT r.id::text,m.manifest->'result'->'summary'->>'sourceAcquiredAt' FROM control.analysis_run r JOIN control.run_artifact m ON m.run_id=r.id WHERE r.project_id=%s AND r.aoi_version_id=%s AND r.algorithm_id='COG_PREPARE'",(PROJECT,AOI)).fetchall()
            self.assertEqual({k:v for k,v in rows},{t['runId']:t['summary']['sourceAcquiredAt'] for t in d['thermal']})
            from check_heat_profile import LST,VEGETATION
            from check_spatial_context import HOTSPOT,CATALOGUE
            with connect() as db: component=db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()[0]
            q=dict(projectId=PROJECT,aoiVersionId=AOI,hotspotRunId=HOTSPOT,catalogueRunId=CATALOGUE,componentId=component,lstRunId=LST,vegetationRunId=VEGETATION,bufferMeters=100)
            bundle=c.get(API+'/study/analysis',params=q);self.assertEqual(bundle.status_code,200,bundle.text);b=bundle.json();schema(b,'StudyAnalysis')
            self.assertEqual(b['profile'],b['diagnosis']['sourceProfile']);self.assertEqual(b['profile'],b['exposure']['sourceProfile'])
            
            for purpose in ['SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']: self.assertEqual(c.get(API+'/study/analysis',params={**q,'purpose':purpose}).status_code,409)
            self.assertEqual(c.get(API+'/study/snapshot',params={'projectId':PROJECT,'aoiVersionId':'00000000-0000-4000-8000-000000000000'}).status_code,404)
        outsider,_=token('outsider');self.assertEqual(httpx.get(API+'/study/snapshot',params={'projectId':PROJECT,'aoiVersionId':AOI},headers={'Authorization':'Bearer '+outsider}).status_code,404)
if __name__=='__main__':unittest.main(verbosity=2)
