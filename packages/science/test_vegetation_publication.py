"""SYNTHETIC original-byte fixtures exercise reproduction and corruption rejection."""
from copy import deepcopy
import hashlib
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from test_landcover import fixture
from vegetation_job import VegetationRunner,BASE,MAP,LICENSE
from vegetation_verification import verify_vegetation

def publication(tmp_path):
    cover,geometry,records=fixture(tmp_path,np.full((40,40),50,dtype='uint8'))
    coordinates=[tuple(map(int,c['cellId'][1:].split('N'))) for c in records]
    l,b=min(x for x,y in coordinates),min(y for x,y in coordinates)
    r,t=max(x for x,y in coordinates)+100,max(y for x,y in coordinates)+100
    blobs={};inputs=[]
    def record(path,name,metadata):
        raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest();blobs[sha]=raw
        return {'asset_name':name,'sha256':sha,'byte_size':len(raw),'metadata':metadata}
    for name in ['red','nir','scl']:
        res=20 if name=='scl' else 10;w,h=(r-l)//res,(t-b)//res
        values=np.full((h,w),4 if name=='scl' else 2000 if name=='red' else 4000,dtype='uint8' if name=='scl' else 'uint16')
        path=tmp_path/(name+'.tif')
        with rasterio.open(path,'w',driver='GTiff',width=w,height=h,count=1,dtype=str(values.dtype),crs='EPSG:32640',transform=from_origin(l,t,res,res),nodata=0) as dst:dst.write(values,1)
        inputs.append(record(path,name,{'acquiredAt':'2023-09-30T07:00:00Z','stacAsset':{'raster:bands':[{'scale':.0001,'offset':-.1,'nodata':0}]}}))
    context=record(cover,'worldcover-map.tif',{**LICENSE,'sourceUrl':BASE+MAP,'fixture':'SYNTHETIC'})
    storage=Mock()
    storage.get_object.side_effect=lambda **kw:{'Body':BytesIO(blobs[kw['Key'].split('/')[-1]])}
    # Uploads append fixture bytes; production writer still performs its normal independent hash readback.
    storage.head_object.side_effect=lambda **kw:{'ContentLength':len(blobs[kw['Key'].split('/')[-1]]),'Metadata':{'sha256':kw['Key'].split('/')[-1]}}
    def store(path,*args,**kw):
        from acquisition import Acquirer
        raw=Path(path).read_bytes();sha=hashlib.sha256(raw).hexdigest();blobs[sha]=raw
        return {'sha256':sha,'byteSize':len(raw),'storageVerified':True,'duplicate':False}
    snapshot={'inputs':inputs,'contextInputs':[context],'geometry':geometry,'geometrySha256':'a'*64,'aoiVersionId':'fixture','runId':'fixture'}
    from unittest.mock import patch
    with patch('acquisition.Acquirer.store',side_effect=store):
        result=VegetationRunner(storage,'private','SYNTHETIC-fixture',lambda:None).run(snapshot)
    return storage,{**snapshot,'result':result}

def test_reproduces_original_bytes_and_rejects_optical_cell_corruption(tmp_path):
    storage,manifest=publication(tmp_path)
    verify_vegetation(storage,'private','SYNTHETIC-fixture',manifest)
    manifest['result']['gridCells'][0]['value']=.999
    with pytest.raises(ValueError,match='Optical cells differ'):verify_vegetation(storage,'private','SYNTHETIC-fixture',manifest)

def test_rejects_classification_area_or_vintage_corruption(tmp_path):
    storage,manifest=publication(tmp_path)
    changed=deepcopy(manifest);changed['result']['landCoverCells'][0][1]=.25
    with pytest.raises(ValueError,match='Land-cover areas differ'):verify_vegetation(storage,'private','SYNTHETIC-fixture',changed)
    next(a for a in manifest['result']['assets'] if a['asset']=='worldcover-map.tif')['metadata']['sourceVintage']=2023
    with pytest.raises(ValueError,match='vintage'):verify_vegetation(storage,'private','SYNTHETIC-fixture',manifest)

def test_vegetation_stops_at_cancelled_lease_before_original_reads():
    storage=Mock()
    class Cancelled(Exception):pass
    def heartbeat():raise Cancelled()
    source={'asset_name':'red','sha256':'a'*64,'byte_size':100,'metadata':{}}
    with pytest.raises(Cancelled):VegetationRunner(storage,'private','SYNTHETIC-fixture',heartbeat).run({'inputs':[source,{**source,'asset_name':'nir'},{**source,'asset_name':'scl'}]})
    storage.upload_file.assert_not_called()
