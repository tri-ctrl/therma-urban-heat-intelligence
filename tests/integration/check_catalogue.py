"""Actual OIDC/API/private-S3 acceptance using clearly synthetic custom files."""
import hashlib
import io
import json
import os
import unittest
import urllib.request
import urllib.error
import uuid
import zipfile
import jsonschema
from check_workspace import API, CONTRACT, call, token


def metadata(mapping):
    return {'semanticType':'surface_temperature','unit':'K','crs':'EPSG:4326','acquiredAt':'2026-07-01T08:00:00Z','scale':1,'offset':0,'nodata':-9999,'nodataReason':None,'license':'Synthetic integration fixture, CC0','accessClass':'INTERNAL','qaMapping':{},'qaReason':'No sensor QA in synthetic fixture','mapping':mapping}


def put_content(id,actor,body):
    request=urllib.request.Request(API+'/datasets/'+id+'/content',method='PUT',data=body,headers={'Authorization':'Bearer '+actor,'Content-Type':'application/octet-stream'})
    try: response=urllib.request.urlopen(request,timeout=45)
    except urllib.error.HTTPError as error: response=error
    with response:
        return response.status,json.load(response)


class CatalogueAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.planner,_=token('planner')
        cls.outsider,_=token('outsider')

    def expect(self,status,method,path,actor=None,body=None):
        actual,result=call(method,path,actor or self.planner,body)
        self.assertEqual(actual,status,f'{method} {path}: {actual}: {result}')
        if result is not None:
            schema='Problem' if status>=400 else 'DatasetPage' if 'items' in result else 'Dataset' if 'filename' in result else 'Project'
            jsonschema.validate(result,{'$ref':'#/components/schemas/'+schema,'components':CONTRACT['components']},format_checker=jsonschema.FormatChecker())
        return result

    def project(self):
        return self.expect(201,'POST','/projects',body={'name':'Synthetic catalogue fixture '+uuid.uuid4().hex,'dataMode':'SYNTHETIC'})['id']

    def initiate(self,project,filename,data,profile):
        return self.expect(201,'POST','/datasets/upload',body={'projectId':project,'filename':filename,'sha256':hashlib.sha256(data).hexdigest(),'byteSize':len(data),'profile':profile})

    def test_csv_original_immutability_lineage_and_project_scope(self):
        project=self.project()
        original=b'lon,lat,time,value\n54.4,24.4,2026-07-01T08:00:00Z,-4.5\n54.4,24.4,2026-07-01T08:01:00Z,0\n54.4,24.4,2026-07-01T08:02:00Z,-9999\n'
        profile=metadata({'longitudeColumn':'lon','latitudeColumn':'lat','timestampColumn':'time','valueColumn':'value'})
        dataset=self.initiate(project,'synthetic.csv',original,profile)
        id=dataset['id']; path='/datasets/'+id
        self.expect(409,'POST',path+'/finalize')
        self.assertEqual(put_content(id,self.outsider,original)[0],404)
        self.assertEqual(put_content(id,self.planner,b'x'*len(original))[0],422)
        status,stored=put_content(id,self.planner,original)
        self.assertEqual(status,200); self.assertEqual(stored['state'],'STORED')
        self.assertEqual(put_content(id,self.planner,original)[0],409)
        hidden=self.expect(404,'GET',path,actor=self.outsider)
        absent=self.expect(404,'GET','/datasets/'+str(uuid.uuid4()),actor=self.outsider)
        self.assertEqual(hidden.get('detail'),absent.get('detail'))
        self.expect(404,'POST',path+'/finalize',actor=self.outsider)
        inspected=self.expect(200,'POST',path+'/finalize')
        self.assertEqual(inspected['state'],'READY')
        self.assertEqual(inspected['dataMode'],'SYNTHETIC')
        self.assertEqual(inspected['reviewStatus'],'PENDING')
        self.assertEqual(inspected['inspection']['sha256'],dataset['sha256'])
        self.assertEqual(inspected['inspection']['metadata']['rawRange']['min'],-4.5)
        self.assertEqual(inspected['inspection']['metadata']['rawRange']['max'],0)
        self.assertIsNone(inspected['inspection']['metadata']['preview'][2]['rawValue'])
        self.assertEqual(self.expect(200,'POST',path+'/finalize'),inspected)
        self.assertNotIn('storageKey',inspected)
        self.assertNotIn('signedUrl',json.dumps(inspected))
        self.assertEqual([item['id'] for item in self.expect(200,'GET','/datasets?projectId='+project)['items']],[id])
        self.expect(404,'GET','/datasets?projectId='+project,actor=self.outsider)
        if os.environ.get('POSTGRES_HOST'):
            from therma_runtime import storage_client
            stored_bytes=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=f'projects/{project}/datasets/{id}/original')['Body'].read()
            self.assertEqual(stored_bytes,original)

    def test_inline_vector_and_malicious_archive(self):
        project=self.project()
        original=json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':{'height':0},'geometry':{'type':'Polygon','coordinates':[[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.4]]]}}]}).encode()
        dataset=self.initiate(project,'synthetic.geojson',original,metadata({'valueField':'height'}))
        self.assertEqual(put_content(dataset['id'],self.planner,original)[0],200)
        inspected=self.expect(200,'POST','/datasets/'+dataset['id']+'/finalize')
        self.assertEqual(inspected['state'],'READY')
        self.assertEqual(inspected['inspection']['metadata']['featureCount'],1)
        invalid=json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':{'height':1},'geometry':{'type':'Polygon','coordinates':[[[54.4,24.4],[54.41,24.41],[54.41,24.4],[54.4,24.41],[54.4,24.4]]]}}]}).encode()
        invalid_dataset=self.initiate(project,'invalid-topology.geojson',invalid,metadata({'valueField':'height'}))
        self.assertEqual(put_content(invalid_dataset['id'],self.planner,invalid)[0],200)
        proposed=self.expect(200,'POST','/datasets/'+invalid_dataset['id']+'/finalize')
        self.assertEqual(proposed['state'],'REJECTED')
        self.assertEqual(proposed['inspection']['repairPreview']['status'],'PROPOSED_NOT_APPLIED')
        self.assertTrue(proposed['inspection']['repairPreview']['requiresReview'])
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as archive:
            for filename in ['../escape.shp','fixture.dbf','fixture.shx','fixture.prj']: archive.writestr(filename,b'explicit malicious test fixture')
        malicious=stream.getvalue()
        dataset=self.initiate(project,'malicious-fixture.zip',malicious,metadata({'valueField':'height'}))
        self.assertEqual(put_content(dataset['id'],self.planner,malicious)[0],200)
        rejected=self.expect(200,'POST','/datasets/'+dataset['id']+'/finalize')
        self.assertEqual(rejected['state'],'REJECTED')
        self.assertIn('Unsafe archive',rejected['failureReason'])
        self.assertEqual(rejected['reviewStatus'],'PENDING')
        if os.environ.get('POSTGRES_HOST'):
            from therma_runtime import storage_client
            retained=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{project}/datasets/{dataset['id']}/original")['Body'].read()
            self.assertEqual(retained,malicious)

    def test_native_raster_geopackage_and_zipped_shapefile(self):
        from pathlib import Path
        root=Path('/app/fixtures')
        if not root.exists(): root=Path(__file__).resolve().parents[1]/'fixtures/uploads'
        manifest=json.loads((root/'manifest.json').read_text())
        project=self.project()
        for filename in ['synthetic-100m.tif','synthetic.gpkg','synthetic-shapefile.zip']:
            with self.subTest(format=filename):
                original=(root/filename).read_bytes()
                self.assertEqual(hashlib.sha256(original).hexdigest(),manifest[filename]['sha256'])
                profile=metadata({'band':1} if filename.endswith('.tif') else {'valueField':'height'})
                if filename.endswith('.tif'): profile['crs']='EPSG:32640'
                else: profile['semanticType']='building_height'; profile['unit']='m'
                dataset=self.initiate(project,filename,original,profile)
                self.assertEqual(put_content(dataset['id'],self.planner,original)[0],200)
                inspected=self.expect(200,'POST','/datasets/'+dataset['id']+'/finalize')
                self.assertEqual(inspected['state'],'READY',inspected['failureReason'])
                self.assertEqual(inspected['inspection']['sha256'],manifest[filename]['sha256'])
                self.assertEqual(inspected['reviewStatus'],'PENDING')
                if filename.endswith('.tif'):
                    self.assertEqual(inspected['inspection']['metadata']['nativeResolution'],{'x':100,'y':100,'unit':'metre'})

    def test_upload_above_one_mib_through_same_origin_proxy(self):
        project=self.project()
        original=b'x'*1048577
        dataset=self.initiate(project,'over-one-mib.csv',original,metadata({'valueColumn':'value','timestampColumn':'time','stationIdColumn':'station'}))
        self.assertEqual(put_content(dataset['id'],self.planner,original)[0],200)
        result=self.expect(200,'POST','/datasets/'+dataset['id']+'/finalize')
        self.assertEqual(result['state'],'REJECTED')

    def test_metadata_and_path_rejection(self):
        project=self.project()
        for filename,profile in [('../outside.csv',metadata({})),('fixture.csv',{}),('file.exe',metadata({})),('valid.csv',{**metadata({}),'acquiredAt':'2026-07-01T08:00:00'})]:
            self.expect(422,'POST','/datasets/upload',body={'projectId':project,'filename':filename,'sha256':'0'*64,'byteSize':10,'profile':profile})
        self.expect(400,'GET','/datasets?projectId='+project+'&limit=101')


if __name__=='__main__':
    unittest.main(verbosity=2)
