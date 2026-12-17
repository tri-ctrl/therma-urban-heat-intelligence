"""Exact-source technical checks; all records here are SYNTHETIC fixtures."""
from io import BytesIO
from unittest.mock import Mock
import hashlib
import pytest
from tile_verification import compact_cells,read_verified


def test_cells_keep_null_reason_and_negative_observation():
    cells=[{'cellId':'E200000N2700000','surfaceTemperatureC':-4.5,'nullReason':None,'validLandFraction':.9},
           {'cellId':'E200100N2700000','surfaceTemperatureC':None,'nullReason':'NO_VALID_LAND_OBSERVATION','validLandFraction':0}]
    result=compact_cells(cells)
    assert result[0]['value']==-4.5 and result[1]['value'] is None
    assert result[1]['nullReason']=='NO_VALID_LAND_OBSERVATION'
    with pytest.raises(ValueError):compact_cells(cells+cells)


def test_private_derived_key_checksum_and_size_guards():
    data=b'SYNTHETIC';sha=hashlib.sha256(data).hexdigest();storage=Mock()
    storage.get_object.side_effect=lambda **kw:{'Body':BytesIO(data)}
    record={'sha256':sha,'byte_size':len(data)}
    assert read_verified(storage,'private','project',record,1024)==data
    assert storage.get_object.call_args.kwargs['Key']==f'projects/project/acquired/{sha}'
    with pytest.raises(ValueError):read_verified(storage,'private','project',{**record,'sha256':'0'*64},1024)
    with pytest.raises(ValueError):read_verified(storage,'private','project',record,2)


def test_independent_verifier_rejects_changed_cells_and_science_pixels(tmp_path):
    import json
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    from cog import prepare_cog
    from tile_verification import verify_tiles
    blobs={};inputs=[];outputs=[]
    for name,semantic in [('surface-temperature-c','surface_temperature'),('valid-land-fraction','fraction'),('missing-reason','categorical')]:
        original=tmp_path/(name+'.tif');values=np.ones((32,32),dtype='uint8' if semantic=='categorical' else 'float32')
        with rasterio.open(original,'w',driver='GTiff',count=1,width=32,height=32,dtype=str(values.dtype),crs='EPSG:32640',transform=from_origin(200000,2700000,100,100),nodata=0) as dst:
            dst.write(values,1);dst.update_tags(fixture='SYNTHETIC',review_status='PENDING')
        output=tmp_path/(name+'-cog.tif');prepare_cog(original,output,semantic)
        for path,records in [(original,inputs),(output,outputs)]:
            raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest();blobs[sha]=raw
            records.append({'asset_name':path.name,'asset':path.name,'sha256':sha,'byteSize':len(raw)})
    records=[{'cellId':'E200000N2699900','surfaceTemperatureC':1.0,'nullReason':None,'validLandFraction':1}]
    raw=json.dumps(records).encode();sha=hashlib.sha256(raw).hexdigest();blobs[sha]=raw
    inputs.append({'asset_name':'grid-cells.json','sha256':sha,'byteSize':len(raw)})
    manifest={'inputs':inputs,'result':{'assets':outputs,'gridCells':compact_cells(records)}}
    storage=Mock();storage.get_object.side_effect=lambda **kw:{'Body':BytesIO(blobs[kw['Key'].split('/')[-1]])}
    verify_tiles(storage,'private','fixture',manifest)
    manifest['result']['gridCells'][0]['value']=0
    with pytest.raises(ValueError,match='cells differ'):verify_tiles(storage,'private','fixture',manifest)
    manifest['result']['gridCells']=compact_cells(records)
    changed=tmp_path/'changed.tif'
    with rasterio.open(tmp_path/'surface-temperature-c.tif','r+') as dst:dst.write(np.full((32,32),2,dtype='float32'),1)
    prepare_cog(tmp_path/'surface-temperature-c.tif',changed,'surface_temperature')
    raw=changed.read_bytes();sha=hashlib.sha256(raw).hexdigest();blobs[sha]=raw;outputs[0].update(sha256=sha,byteSize=len(raw))
    with pytest.raises(ValueError,match='pixels'):verify_tiles(storage,'private','fixture',manifest)


def test_cog_runner_stops_on_revoked_lease_before_publication(tmp_path):
    from cog_job import COGRunner
    storage=Mock()
    class RevokedLease(Exception):pass
    def heartbeat():raise RevokedLease()
    inputs=[{'asset_name':name} for name in ['surface-temperature-c.tif','valid-land-fraction.tif','missing-reason.tif','grid-cells.json']]
    with pytest.raises(RevokedLease):COGRunner(storage,'private','fixture',heartbeat).run({'inputs':inputs})
    storage.get_object.assert_not_called();storage.put_object.assert_not_called()
