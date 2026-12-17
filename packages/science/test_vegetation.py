"""SYNTHETIC numerical/QA fixtures; no observation or validation claim."""
import numpy as np
import pytest
from vegetation import ndvi_window,reflectance,process_ndvi
from acquisition import AcquisitionInvalid

BAND={'scale':.0001,'offset':-.1,'nodata':0}


def test_offsets_qa_nulls_zero_and_negative_indices():
    red=np.array([[2000,4000,2000,0,1000,500,2000,2000]],dtype='uint16')
    nir=np.array([[4000,2000,2000,4000,1000,4000,4000,4000]],dtype='uint16')
    scl=np.array([[4,5,4,4,4,4,6,9]],dtype='uint8')
    values,reasons=ndvi_window(red,nir,scl,BAND,BAND)
    np.testing.assert_allclose(values[0,:3],[.5,-.5,0],rtol=0,atol=1e-12)
    assert np.isnan(values[0,3:]).all()
    assert reasons.tolist()==[[0,0,0,1,4,6,2,3]]
    assert not np.isclose(values[0,0],(4000-2000)/(4000+2000))


def test_reject_missing_radiometry_double_scaling_and_unbounded_windows():
    with pytest.raises(AcquisitionInvalid):reflectance(np.array([2000],dtype='uint16'),{'scale':.0001})
    with pytest.raises(AcquisitionInvalid):reflectance(np.array([.2],dtype='float32'),BAND)
    with pytest.raises(AcquisitionInvalid):reflectance(np.array([2000],dtype='uint16'),{**BAND,'scale':0})
    with pytest.raises(AcquisitionInvalid):ndvi_window(np.ones((513,512),dtype='uint16'),np.ones((513,512),dtype='uint16'),np.ones((513,512),dtype='uint8'),BAND,BAND)


def test_100m_grid_area_weighting_and_20m_qa(tmp_path):
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import transform_geom
    from shapely.geometry import box,mapping
    paths={}
    for name in ['red','nir','scl']:
        qa=name=='scl';size=10 if qa else 20;res=20 if qa else 10
        values=np.full((size,size),4 if qa else 2000 if name=='red' else 4000,dtype='uint8' if qa else 'uint16')
        if qa:values[:5,:5]=6
        path=tmp_path/(name+'.tif');paths[name]=path
        with rasterio.open(path,'w',driver='GTiff',count=1,width=size,height=size,dtype=str(values.dtype),crs='EPSG:32640',transform=from_origin(240000,2710000,res,res),nodata=0) as dst:dst.write(values,1)
    geometry=transform_geom('EPSG:32640','EPSG:4326',mapping(box(240000,2709800,240200,2710000)))
    result=process_ndvi(paths,{'red':BAND,'nir':BAND},geometry,tmp_path/'output')
    assert result['aoiCells']==4 and result['acceptedCells']==3
    assert result['nativeSclMeters']==20 and result['landCoverStatus']=='NOT_IMPLEMENTED'
    assert result['canopyFraction'] is None and result['independentValidation']=='NOT_PERFORMED'
    with rasterio.open(tmp_path/'output/ndvi.tif') as raster:
        values=raster.read(1);assert raster.res==(100,100) and np.isnan(values[0,0])
        np.testing.assert_allclose(values[np.isfinite(values)],.5,rtol=0,atol=1e-7)
    with rasterio.open(paths['scl'],'r+') as raster:raster.write(np.full((10,10),6,dtype='uint8'),1)
    missing=process_ndvi(paths,{'red':BAND,'nir':BAND},geometry,tmp_path/'all-missing')
    assert missing['acceptedCells']==0 and missing['minimumNdvi'] is None and missing['maximumNdvi'] is None
    assert missing['summaryMissingReason']=='NO_ACCEPTED_OPTICAL_GRID_CELLS'


def test_explicit_native_masks_survive_radiometry():
    raw=np.ma.array([[2000,4000]],mask=[[True,False]],dtype='uint16')
    values=reflectance(raw,BAND)
    assert np.isnan(values[0,0]) and np.isclose(values[0,1],.3)
    assert raw.mask.tolist()==[[True,False]]
