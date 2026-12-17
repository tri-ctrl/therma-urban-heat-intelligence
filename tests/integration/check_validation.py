"""Read-only retained local manifest identity and API reproducibility; no science execution."""
import hashlib
import json
import os
import unittest
import httpx
from therma_runtime import storage_client
from check_database import connect
from check_workspace import API, token
from check_hotspots import schema
from check_spatial_context import PROJECT, AOI, HOTSPOT, CATALOGUE
from check_heat_profile import LST, VEGETATION

class ValidationPrivacy(unittest.TestCase):
    def test_anonymous_denied(self):
        self.assertEqual(httpx.post(API+'/validation/status',json={}).status_code,401)

@unittest.skipUnless(os.environ.get('THERMA_REAL_VALIDATION')=='1','Requires retained approved publications')
class ValidationReal(unittest.TestCase):
    def test_local_manifest_bytes_reproduce_stored_hashes_and_status_is_repeatable_without_promoting_science(self):
        verified=[]
        with connect() as db:
            for run in (HOTSPOT,CATALOGUE,LST,VEGETATION):
                sha,size,lease,stored=db.execute('SELECT sha256,byte_size,lease_token,manifest FROM control.run_artifact WHERE run_id=%s',(run,)).fetchone()
                self.assertTrue(0<size<=614400)
                response=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=f'projects/{PROJECT}/runs/{run}/attempts/{lease}/manifest.json')
                with response['Body'] as source: raw=source.read(size+1)
                self.assertEqual(len(raw),size);self.assertEqual(hashlib.sha256(raw).hexdigest(),sha);self.assertEqual(json.loads(raw),stored)
                verified.append({'runId':run,'manifestSha256':sha})
            component=db.execute('SELECT component_id FROM therma.hotspot_component WHERE run_id=%s ORDER BY component_id LIMIT 1',(HOTSPOT,)).fetchone()[0]
        selection=dict(projectId=PROJECT,aoiVersionId=AOI,hotspotRunId=HOTSPOT,catalogueRunId=CATALOGUE,componentId=component,lstRunId=LST,vegetationRunId=VEGETATION,bufferMeters=100)
        planner,_=token('planner');outsider,_=token('outsider');body={'selection':selection,'purpose':'RESEARCH'}
        with httpx.Client(timeout=30,headers={'Authorization':'Bearer '+planner}) as c:
            a=c.post(API+'/validation/status',json=body);self.assertEqual(a.status_code,200,a.text);data=a.json();schema(data,'ValidationStatus')
            self.assertEqual(data,c.post(API+'/validation/status',json=body).json())
            self.assertEqual(data['independentValidation'],'NOT_PERFORMED');self.assertFalse(data['restrictedReleaseAllowed'])
            self.assertTrue(all(data['independentReference'][k] is None for k in ('matchedSampleSize','biasK','maeK','rmseK')))
            self.assertEqual(c.post(API+'/validation/status',json={**body,'approved':True}).status_code,400)
            self.assertEqual(c.post(API+'/validation/status',json={**body,'purpose':'SCIENTIFIC_RELEASE'}).status_code,409)
            self.assertEqual(c.post(API+'/validation/status',json=body,headers={'Authorization':'Bearer '+outsider}).status_code,404)
        print(json.dumps({'technicalManifestIdentity':'PASS','verified':verified,'independentValidation':'NOT_PERFORMED','referenceStatistics':None},sort_keys=True))

if __name__=='__main__':unittest.main(verbosity=2)
