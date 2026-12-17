"""Synthetic COG format fixtures; no observation or scientific validation claim."""
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from cog import prepare_cog
from acquisition import AcquisitionInvalid


def source(tmp_path,categorical=False):
    values=np.tile(np.arange(400),(400,1)).astype('uint8' if categorical else 'float32')
    if not categorical:values[:10,:]=np.nan
    path=tmp_path/'synthetic.tif'
    with rasterio.open(path,'w',driver='GTiff',count=1,width=400,height=400,dtype=str(values.dtype),crs='EPSG:32640',transform=from_origin(240000,2710000,100,100),nodata=0 if categorical else np.nan) as dst:
        dst.write(values,1);dst.update_tags(unit='class' if categorical else 'degree_Celsius',review_status='PENDING',fixture='SYNTHETIC')
    return path


def test_continuous_cog_keeps_pixels_masks_crs_and_source(tmp_path):
    path=source(tmp_path);before=path.read_bytes()
    result=prepare_cog(path,tmp_path/'continuous-cog.tif','surface_temperature')
    assert result['overviewFactors']==[2,4,8] and result['overviewResampling']=='AVERAGE'
    assert result['sourcePixelsUnchanged'] and result['sourceMasksUnchanged'] and path.read_bytes()==before
    assert result['tags']['fixture']=='SYNTHETIC'


def test_categorical_cog_uses_nearest_and_preserves_codes(tmp_path):
    path=source(tmp_path,True)
    result=prepare_cog(path,tmp_path/'category-cog.tif','categorical')
    assert result['overviewResampling']=='NEAREST' and result['tags']['unit']=='class'


def test_reject_unknown_semantics_and_source_overwrite(tmp_path):
    path=source(tmp_path)
    with pytest.raises(AcquisitionInvalid):prepare_cog(path,path,'surface_temperature')
    with pytest.raises(AcquisitionInvalid):prepare_cog(path,tmp_path/'unknown.tif','guess')
