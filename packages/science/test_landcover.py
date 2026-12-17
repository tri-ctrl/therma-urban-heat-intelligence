"""Synthetic categorical fixtures test area conservation and missing-data policy."""
import math
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform_geom
from shapely.geometry import box,mapping,shape
from landcover import process_landcover
from acquisition import AcquisitionInvalid

def fixture(tmp_path,values):
    path=tmp_path/'cover.tif';res=1/12000;h,w=values.shape
    with rasterio.open(path,'w',driver='GTiff',width=w,height=h,count=1,dtype='uint8',crs='EPSG:4326',transform=from_origin(54.4,24.5,res,res),nodata=0) as dst:dst.write(values,1)
    geometry=mapping(box(54.4,24.5-h*res,54.4+w*res,24.5))
    aoi=shape(transform_geom('EPSG:4326','EPSG:32640',geometry));l,b,r,t=aoi.bounds
    records=[]
    for x in range(math.floor(l/100)*100,math.ceil(r/100)*100,100):
        for y in range(math.floor(b/100)*100,math.ceil(t/100)*100,100):
            if aoi.intersection(box(x,y,x+100,y+100)).area>1e-6:records.append({'cellId':f'E{x}N{y}'})
    return path,geometry,records

def test_class_area_conservation_and_historical_no_canopy(tmp_path):
    values=np.full((40,40),50,dtype='uint8');values[:,20:]=80
    result,cells=process_landcover(*fixture(tmp_path,values))
    assert result['acceptedCells']>0 and result['validClassifiedAreaFraction']==pytest.approx(1,abs=1e-5)
    assert sum(result['classFractionOfAoi'].values())==pytest.approx(1,abs=1e-5)
    assert result['classFractionOfAoi']['50']==pytest.approx(.5,abs=1e-5)
    assert result['sourceVintage']==2021 and result['historicalAlignment'] is False
    assert result['studyPeriodInferenceEnabled'] is False and result['canopyFraction'] is None
    assert all(c[3] is None if c[2] else sum(c[3].values())==pytest.approx(1,abs=1e-5) for c in cells)

def test_missing_invalid_and_partial_coverage_are_not_classes(tmp_path):
    values=np.full((40,40),10,dtype='uint8');values[:20]=0;values[20:30]=255
    path,geometry,records=fixture(tmp_path,values)
    result,cells=process_landcover(path,geometry,records)
    assert result['sourceNodataAreaM2']>0 and result['invalidClassAreaM2']>0
    assert result['validClassifiedAreaFraction']==pytest.approx(.25,abs=1e-5)
    assert all(c[3] is None for c in cells if c[2])
    with rasterio.open(path,'r+') as dst:dst.write(np.zeros((40,40),dtype='uint8'),1)
    missing,cells=process_landcover(path,geometry,records)
    assert missing['acceptedCells']==0 and all(c[3] is None and c[2] for c in cells)
    assert missing['canopyFraction'] is None

def test_uncovered_aoi_and_resource_grid_fail_closed(tmp_path):
    path,geometry,records=fixture(tmp_path,np.full((40,40),60,dtype='uint8'))
    expanded=mapping(box(54.4,24.5-60/12000,54.4+40/12000,24.5))
    # Keep known intersecting grid cells; no data is invented outside original bounds.
    result,_=process_landcover(path,expanded,records)
    assert result['uncoveredAreaM2']>0
    with pytest.raises(AcquisitionInvalid):process_landcover(path,geometry,records*2501)
