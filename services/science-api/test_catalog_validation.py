"""Explicit synthetic file fixtures for structural input validation."""
import copy
import hashlib
import json
from pathlib import Path
import stat
import zipfile
import pytest
from catalog_validation import InputRejected, inspect_input, safe_shapefile_archive, validate_profile


def profile(mapping=None, crs='EPSG:4326'):
    return {'semanticType':'surface_temperature','unit':'K','crs':crs,'acquiredAt':'2026-07-01T12:00:00+04:00',
            'scale':1.0,'offset':0.0,'nodata':-9999,'nodataReason':None,'license':'Synthetic test fixture, CC0',
            'accessClass':'INTERNAL','qaMapping':{},'qaReason':'Synthetic fixture has no sensor QA','mapping':mapping or {'band':1}}


def inspect(tmp_path, path, metadata):
    output = tmp_path/'expanded'
    output.mkdir(exist_ok=True)
    return inspect_input(path,path.name,metadata,output)


def test_geotiff_preserves_native_metadata_and_negative_zero_values(tmp_path):
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    path=tmp_path/'fixture.tif'
    with rasterio.open(path,'w',driver='GTiff',width=2,height=2,count=1,dtype='float32',crs='EPSG:32640',transform=from_origin(450000,2700000,100,100),nodata=-9999) as target:
        target.write(np.array([[-4.5,0.0],[302.0,-9999]],dtype='float32'),1)
    result=inspect(tmp_path,path,profile(crs='EPSG:32640'))
    assert result['reviewStatus']=='PENDING'
    assert result['metadata']['nativeResolution']=={'x':100.0,'y':100.0,'unit':'metre'}
    assert result['metadata']['preview'][0]['rawValue']==-4.5
    assert result['metadata']['preview'][1]['rawValue']==0
    assert result['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
    assert result['profile']['acquiredAt']=='2026-07-01T08:00:00Z'
    with pytest.raises(InputRejected,match='CRS'):
        inspect(tmp_path,path,profile())


def test_csv_mapping_timestamps_missing_values_and_range(tmp_path):
    path=tmp_path/'fixture.csv'
    path.write_text('lon,lat,time,value\n54.4,24.4,2026-07-01T12:00:00+04:00,-4.5\n54.4,24.4,2026-07-01T08:01:00Z,0\n54.4,24.4,2026-07-01T08:02:00Z,-9999\n')
    metadata=profile({'longitudeColumn':'lon','latitudeColumn':'lat','timestampColumn':'time','valueColumn':'value'})
    result=inspect(tmp_path,path,metadata)
    assert result['metadata']['recordCount']==3
    assert result['metadata']['missingCount']==1
    assert result['metadata']['rawRange']['min']==-4.5
    assert result['metadata']['rawRange']['max']==0
    assert result['metadata']['preview'][2]['rawValue'] is None
    assert result['metadata']['preview'][2]['missingReason']
    assert result['metadata']['nativeResolution'] is None
    path.write_text('lon,lat,time,value\n54.4,24.4,2026-07-01T12:00:00,302\n')
    with pytest.raises(InputRejected,match='Ambiguous timestamp'):
        inspect(tmp_path,path,metadata)


@pytest.mark.parametrize('driver,extension', [('GeoJSON','.geojson'),('GPKG','.gpkg'),('ESRI Shapefile','.shp')])
def test_vector_formats_with_explicit_value_field(tmp_path,driver,extension):
    import fiona
    path=tmp_path/('fixture'+extension)
    with fiona.open(path,'w',driver=driver,crs='EPSG:4326',schema={'geometry':'Polygon','properties':{'height':'float'}}) as target:
        target.write({'geometry':{'type':'Polygon','coordinates':[[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.4]]]},'properties':{'height':0.0}})
    if extension=='.shp':
        archive=tmp_path/'fixture.zip'
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as target:
            for item in tmp_path.glob('fixture.*'):
                if item.suffix!='.zip': target.write(item,item.name)
        path=archive
    result=inspect(tmp_path,path,profile({'valueField':'height'}))
    assert result['metadata']['featureCount']==1
    assert result['metadata']['preview'][0]['rawValue']==0
    assert result['metadata']['nativeResolution'] is None


def test_invalid_vector_topology_is_rejected_without_repair(tmp_path):
    path=tmp_path/'invalid.geojson'
    path.write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':{'value':1},'geometry':{'type':'Polygon','coordinates':[[[54,24],[54.01,24.01],[54.01,24],[54,24.01],[54,24]]]}}]}))
    original=path.read_bytes()
    with pytest.raises(InputRejected,match='topology') as rejected:
        inspect(tmp_path,path,profile({'valueField':'value'}))
    assert rejected.value.repair_preview['status']=='PROPOSED_NOT_APPLIED'
    assert rejected.value.repair_preview['requiresReview'] is True
    assert path.read_bytes()==original


@pytest.mark.parametrize('bad_name', ['../escape.shp','/escape.shp','folder/escape.shp','..\\escape.shp','drive:escape.shp','script.py'])
def test_archive_traversal_and_unsupported_members_are_rejected_before_extraction(tmp_path,bad_name):
    path=tmp_path/'malicious.zip'
    with zipfile.ZipFile(path,'w') as archive:
        for name in ['fixture.shx','fixture.dbf',bad_name]: archive.writestr(name,b'fixture')
    output=tmp_path/'out'; output.mkdir()
    with pytest.raises(InputRejected): safe_shapefile_archive(path,output)
    assert list(output.iterdir())==[]
    assert not (tmp_path/'escape.shp').exists()


def test_archive_symlink_duplicate_and_decompression_bomb(tmp_path):
    for kind in ['symlink','duplicate','bomb']:
        path=tmp_path/(kind+'.zip')
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as archive:
            for name in ['fixture.shp','fixture.shx','fixture.dbf','fixture.prj']: archive.writestr(name,b'x')
            if kind=='symlink':
                info=zipfile.ZipInfo('link.cpg'); info.create_system=3; info.external_attr=(stat.S_IFLNK|0o777)<<16
                archive.writestr(info,'../outside')
            elif kind=='duplicate': archive.writestr('FIXTURE.SHP',b'x')
            else: archive.writestr('fixture.cpg',b'x'*100000)
        output=tmp_path/kind; output.mkdir()
        with pytest.raises(InputRejected): safe_shapefile_archive(path,output)
        assert not list(output.iterdir())


def test_metadata_never_defaults_unknown_nodata_qa_or_time(tmp_path):
    for field,value in [('acquiredAt','2026-07-01T12:00:00'),('unit',''),('license',''),('scale',0),('crs',''),('crs','http://127.0.0.1/private'),('semanticType','temperature')]:
        metadata=profile(); metadata[field]=value
        with pytest.raises(InputRejected): validate_profile(metadata)
    metadata=profile(); metadata['nodata']=None; metadata['nodataReason']=None
    with pytest.raises(InputRejected): validate_profile(metadata)
    metadata=profile(); metadata['qaReason']=''
    with pytest.raises(InputRejected): validate_profile(metadata)


def test_csv_time_range_compares_fractional_seconds_numerically(tmp_path):
    path=tmp_path/'fractional.csv'
    path.write_text('station,time,value\ns1,2026-07-01T08:00:00.1Z,1\ns1,2026-07-01T08:00:00Z,2\n')
    result=inspect(tmp_path,path,profile({'stationIdColumn':'station','timestampColumn':'time','valueColumn':'value'}))
    assert result['metadata']['timeRange']['start']=='2026-07-01T08:00:00Z'
    assert result['metadata']['timeRange']['end']=='2026-07-01T08:00:00.100000Z'


def test_disguised_virtual_dataset_and_external_crs_are_rejected(tmp_path):
    for body in ['<OGRVRTDataSource><OGRVRTLayer name="external"><SrcDataSource>http://127.0.0.1/private</SrcDataSource></OGRVRTLayer></OGRVRTDataSource>', json.dumps({'type':'FeatureCollection','crs':{'type':'link','properties':{'href':'http://127.0.0.1/private'}},'features':[]})]:
        path=tmp_path/'disguised.geojson'; path.write_text(body)
        with pytest.raises(InputRejected): inspect(tmp_path,path,profile({'valueField':'value'}))
