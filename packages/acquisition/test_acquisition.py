"""Explicit synthetic unit fixtures for connector mechanics and QA, never observations."""
import hashlib
import io
from pathlib import Path
import tempfile
import httpx
import numpy as np
import pytest
from botocore.exceptions import ClientError
from acquisition import (Acquirer, AcquisitionInvalid, PublicHTTP, landsat_valid,
                         sentinel_valid, safe_url, validate_config, public_metadata)

STUDY = {'startDate': '2023-01-01', 'endDate': '2026-12-31'}


def test_config_bounds_and_approved_dates():
    assert validate_config({}, STUDY)['maxScenes'] == 1
    for config in [{'startDate': '2022-01-01'}, {'endDate': '2027-01-01'}, {'maxScenes': True},
                   {'maxPages': 0}, {'minValidFraction': float('nan')}, {'gridMeters': 30}]:
        with pytest.raises(AcquisitionInvalid):
            validate_config(config, STUDY)


def test_source_allowlist_and_redaction():
    for url in ['http://127.0.0.1/a', 'https://example.org/a', 'https://user@planetarycomputer.microsoft.com/a',
                'https://planetarycomputer.microsoft.com:444/a', 'https://planetarycomputer.microsoft.com.evil.org/a']:
        with pytest.raises(AcquisitionInvalid):
            safe_url(url)
    assert public_metadata({'href': 'https://planetarycomputer.microsoft.com/a?sig=private'}) == {'href': 'https://planetarycomputer.microsoft.com/a'}


def test_landsat_water_cloud_shadow_fill_saturation_and_quality():
    config = validate_config({}, STUDY)
    dn = np.array([45000]*10+[0], dtype=np.uint16)
    qa = np.array([0,128,1,2,4,8,16,32,0,0,0], dtype=np.uint16)
    sat = np.array([0]*8+[1,0,0], dtype=np.uint16)
    uncertainty = np.array([100]*9+[400,100])
    valid, water = landsat_valid(dn,qa,sat,uncertainty,np.full(11,200),config)
    assert valid.tolist() == [True]+[False]*10
    assert water.tolist() == [False,True]+[False]*9
    valid, _ = landsat_valid(np.array([45000]),np.array([0]),np.array([0]),np.array([100]),np.array([50]),config)
    assert not valid[0]


def test_sentinel_water_shadow_cloud_snow_and_unclassified():
    valid, water = sentinel_valid(np.arange(12))
    assert np.flatnonzero(valid).tolist() == [4,5]
    assert np.flatnonzero(water).tolist() == [6]


def test_retry_rate_limit_and_exact_transfer(tmp_path):
    calls = []
    def response(request):
        calls.append(request)
        return httpx.Response(429,headers={'retry-after':'1'}) if len(calls)==1 else httpx.Response(200,content=b'actual-test-bytes')
    client=httpx.Client(transport=httpx.MockTransport(response))
    beats=[]
    transfer=PublicHTTP(lambda:beats.append(1),client,sleep=lambda seconds:None)
    result=transfer.fetch('https://planetarycomputer.microsoft.com/test',tmp_path/'bytes')
    assert result['attempts']==2 and result['sha256']==hashlib.sha256(b'actual-test-bytes').hexdigest()
    assert beats


def test_truncated_transfer_is_retried(tmp_path):
    client=httpx.Client(transport=httpx.MockTransport(lambda request:httpx.Response(200,content=b'tiny',headers={'content-length':'10'})))
    with pytest.raises(RuntimeError,match='exhausted'):
        PublicHTTP(lambda:None,client,sleep=lambda seconds:None).fetch('https://planetarycomputer.microsoft.com/test',tmp_path/'bytes')


def test_no_redirects_bad_checksum_or_quota(tmp_path):
    for response in [httpx.Response(302,headers={'location':'http://127.0.0.1'}),
                     httpx.Response(200,content=b'wrong',headers={'content-md5':'bad'}),
                     httpx.Response(200,content=b'larger',headers={'content-length':'6'})]:
        client=httpx.Client(transport=httpx.MockTransport(lambda request:response))
        with pytest.raises(AcquisitionInvalid):
            PublicHTTP(lambda:None,client).fetch('https://planetarycomputer.microsoft.com/test',tmp_path/'bytes',max_bytes=5)

def test_unrequested_partial_response_is_rejected_with_safe_http_diagnostic(tmp_path):
    client=httpx.Client(transport=httpx.MockTransport(lambda request:httpx.Response(206,content=b'partial',headers={'content-range':'bytes 0-6/99'})))
    with pytest.raises(AcquisitionInvalid,match='HTTP status 206') as error:
        PublicHTTP(lambda:None,client).fetch('https://planetarycomputer.microsoft.com/test?sig=private',tmp_path/'bytes')
    assert 'sig=' not in str(error.value) and 'https://' not in str(error.value)


class MemoryStorage:
    """In-memory S3 protocol fixture; real S3 is exercised by integration acceptance."""
    def __init__(self): self.objects={}; self.uploads=0
    def head_object(self,Bucket,Key):
        if Key not in self.objects:
            raise ClientError({'Error':{'Code':'404'}},'HeadObject')
        value=self.objects[Key]
        return {'ContentLength':len(value),'Metadata':{'sha256':hashlib.sha256(value).hexdigest()}}
    def upload_file(self,path,bucket,key,ExtraArgs,Config,Callback):
        self.objects[key]=Path(path).read_bytes(); self.uploads+=1; Callback(len(self.objects[key]))
    def get_object(self,Bucket,Key):
        if Key not in self.objects: raise ClientError({'Error':{'Code':'404'}},'GetObject')
        return {'Body':io.BytesIO(self.objects[Key])}
    def put_object(self,Bucket,Key,Body,**kwargs): self.objects[Key]=Body


def test_persistent_checksum_duplicate_and_corruption(tmp_path):
    path=tmp_path/'bytes';path.write_bytes(b'fixture')
    info={'sha256':hashlib.sha256(b'fixture').hexdigest(),'byteSize':7}
    storage=MemoryStorage(); acquirer=Acquirer(storage,'fixture','project',lambda:None)
    assert not acquirer.store(path,info)['duplicate']
    assert acquirer.store(path,info)['duplicate'] and storage.uploads==1
    storage.objects[next(iter(storage.objects))]=b'corrupt'
    with pytest.raises(AcquisitionInvalid): acquirer.store(path,info)

def test_missing_advertised_json_uses_verified_native_xml_with_explicit_lineage(tmp_path,monkeypatch):
    import json
    import rasterio
    from rasterio.transform import from_origin
    from acquisition import ProviderHTTPError,ASSETS
    image=tmp_path/'SYNTHETIC.tif'
    with rasterio.open(image,'w',driver='GTiff',width=1,height=1,count=1,dtype='uint16',crs='EPSG:32640',transform=from_origin(200000,2700000,30,30),nodata=0) as dst:dst.write(np.array([[45000]],dtype='uint16'),1)
    raw=image.read_bytes();xml=b'<LANDSAT_METADATA_FILE>SYNTHETIC native metadata fixture</LANDSAT_METADATA_FILE>'
    names=ASSETS['LANDSAT']+['mtl.xml']
    item={'id':'SYNTHETIC','collection':'landsat-c2-l2','properties':{'datetime':'2023-06-04T06:45:00Z','platform':'landsat-9'},
          'assets':{name:{'href':'https://planetarycomputer.microsoft.com/'+name} for name in names}}
    class HTTP:
        missing='mtl.json'
        def json(self,url,directory,params):return {'href':params['href']}
        def fetch(self,url,path):
            if path.name==self.missing:raise ProviderHTTPError(404)
            data=xml if path.name=='mtl.xml' else raw;path.write_bytes(data)
            return {'sha256':hashlib.sha256(data).hexdigest(),'byteSize':len(data)}
    monkeypatch.setattr('acquisition.discover',lambda *a:([item],{'collectionMetadata':{'license':'SYNTHETIC'}}))
    monkeypatch.setattr('acquisition.coverage',lambda *a:{'status':'SUFFICIENT'})
    storage=MemoryStorage();http=HTTP();snapshot={'config':{},'study':STUDY,'geometry':{},'provider':'LANDSAT','approvalId':'SYNTHETIC'}
    result=Acquirer(storage,'fixture','SYNTHETIC-project',lambda:None,http=http).run(snapshot)
    metadata=next(a for a in result['assets'] if a['asset']=='mtl.xml')
    assert metadata['sha256']==hashlib.sha256(xml).hexdigest() and metadata['metadata']['nativeMetadataFormat']=='USGS_MTL_XML'
    assert metadata['metadata']['nativeMetadataFallback']=={'advertisedAsset':'mtl.json','httpStatus':404,'selectedNativeAsset':'mtl.xml'}
    assert not any(a['asset']=='mtl.json' for a in result['assets'])
    assert storage.objects[f"projects/SYNTHETIC-project/acquired/{metadata['sha256']}"]==xml
    http.missing='lwir11'
    with pytest.raises(AcquisitionInvalid,match='lwir11'):Acquirer(storage,'fixture','SYNTHETIC-project',lambda:None,http=http).run(snapshot)


def test_cancellation_stops_before_request(tmp_path):
    def cancel(): raise InterruptedError('cancelled fixture')
    client=httpx.Client(transport=httpx.MockTransport(lambda request:pytest.fail('Request after cancellation')))
    with pytest.raises(InterruptedError):
        PublicHTTP(cancel,client).fetch('https://planetarycomputer.microsoft.com/test',tmp_path/'bytes')


def test_temporal_matching_is_explicit_and_bounded():
    from datetime import datetime, timezone
    from acquisition import temporal_match
    config=validate_config({'referenceDatetime':'2023-09-24T06:46:36Z','sentinelMatchDays':15},STUDY)
    assert temporal_match(datetime(2023,9,30,tzinfo=timezone.utc),config)
    assert not temporal_match(datetime(2023,8,1,tzinfo=timezone.utc),config)
    assert temporal_match(datetime(2026,9,1,tzinfo=timezone.utc),validate_config({},STUDY))
    for config in [{'referenceDatetime':'2023-09-24'},{'referenceDatetime':'2027-01-01T00:00:00Z'}]:
        with pytest.raises(AcquisitionInvalid): validate_config(config,STUDY)


def test_compressed_catalogue_uses_decoded_byte_quota_not_wire_content_length(tmp_path):
    import gzip
    body=b'{"features":[]}'*20
    compressed=gzip.compress(body)
    client=httpx.Client(transport=httpx.MockTransport(lambda request:httpx.Response(200,content=compressed,headers={'content-encoding':'gzip','content-length':str(len(compressed))})))
    info=PublicHTTP(lambda:None,client).fetch('https://earth-search.aws.element84.com/v1/search',tmp_path/'response',max_bytes=1024)
    assert (tmp_path/'response').read_bytes()==body
    assert info['byteSize']==len(body)


def test_native_osm_fallback_preserves_original_and_derived_lineage(tmp_path):
    import json
    import shutil
    import subprocess
    from unittest.mock import Mock
    if not shutil.which('osmium'):
        pytest.skip('Native osmium runtime required')
    # Explicit small SYNTHETIC OSM protocol fixture, not a substitute observation.
    xml=tmp_path/'synthetic.osm'
    xml.write_text('''<osm version="0.6"><node id="1" lat="24.49" lon="54.40" version="1" timestamp="2023-09-24T00:00:00Z"/>
    <node id="2" lat="24.49" lon="54.41" version="1" timestamp="2023-09-24T00:00:00Z"/>
    <node id="3" lat="24.50" lon="54.41" version="1" timestamp="2023-09-24T00:00:00Z"/>
    <node id="4" lat="24.50" lon="54.40" version="1" timestamp="2023-09-24T00:00:00Z"/>
    <way id="10" version="1" timestamp="2023-09-24T00:00:00Z"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="4"/><nd ref="1"/><tag k="building" v="yes"/></way></osm>''')
    original=tmp_path/'synthetic.osm.pbf'
    subprocess.run(['osmium','cat',str(xml),'-o',str(original)],check=True)
    md5=hashlib.md5(original.read_bytes(),usedforsecurity=False).hexdigest()
    class FixtureHTTP:
        client=Mock()
        client.head.return_value=httpx.Response(307,headers={'location':'http://download.geofabrik.de/asia/gcc-states/gcc-states-230924.osm.pbf'})
        def json(self,url,directory):
            return {'type':'Polygon','coordinates':[[[54.3,24.4],[54.5,24.4],[54.5,24.6],[54.3,24.6],[54.3,24.4]]]}
        def fetch(self,url,path,**kwargs):
            raw=(md5+'  gcc-states-latest.osm.pbf\n').encode() if url.endswith('.md5') else original.read_bytes()
            path.write_bytes(raw)
            return {'sha256':hashlib.sha256(raw).hexdigest(),'byteSize':len(raw),'lastModified':'2023-09-24T00:00:00Z'}
    output=tmp_path/'output';output.mkdir()
    geometry={'type':'Polygon','coordinates':[[[54.395,24.485],[54.415,24.485],[54.415,24.505],[54.395,24.505],[54.395,24.485]]]}
    assets,observations,report=Acquirer(MemoryStorage(),'fixture','project',lambda:None,http=FixtureHTTP()).geofabrik(output,geometry)
    assert {a['asset'] for a in assets}>={'original.osm.pbf','context.osm.pbf','context.geojson','provider.md5'}
    assert observations[0]['elements']>0 and observations[0]['historicalAlignment'] is False
    assert report['sourceExtentVerified'] and report['metadata']['upstreamMd5']==md5
    assert all(a['storageVerified'] for a in assets)
