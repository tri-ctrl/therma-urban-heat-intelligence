"""Explicit synthetic fixtures validate A01 math/masks; they are not real observations."""
import json
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform_geom
from shapely.geometry import box,mapping
from acquisition import AcquisitionInvalid
from lst import process_lst,scale_temperature,validate_parameters,verify_scaling,verify_native_mtl


def fixture(tmp_path,dn=45000,water=False,cloud=False):
    tmp_path.mkdir(parents=True,exist_ok=True)
    profile=dict(driver='GTiff',height=4,width=4,count=1,crs='EPSG:32640',transform=from_origin(240000,2710000,30,30))
    data=np.full((4,4),dn,dtype=np.uint16)
    qa=np.zeros((4,4),dtype=np.uint16)
    if water: qa[0,:]=128
    if cloud: qa[:,:]=8
    paths={}
    for name,values in [('lwir11',data),('qa_pixel',qa),('qa_radsat',np.zeros_like(data)),('qa',np.full_like(data,100)),('cdist',np.full_like(data,200))]:
        path=tmp_path/(name+'.tif')
        with rasterio.open(path,'w',**profile,dtype=str(values.dtype)) as dst:dst.write(values,1)
        paths[name]=path
    metadata={'LANDSAT_METADATA_FILE':{'LEVEL2_SURFACE_TEMPERATURE_PARAMETERS':{'TEMPERATURE_MULT_BAND_ST_B10':'.00341802','TEMPERATURE_ADD_BAND_ST_B10':'149'}}}
    paths['mtl.json']=tmp_path/'mtl.json';paths['mtl.json'].write_text(json.dumps(metadata))
    geometry=transform_geom('EPSG:32640','EPSG:4326',mapping(box(240000,2709900,240100,2710000)))
    return paths,geometry


def test_dn_scaling_preserves_zero_as_missing_and_negative_temperature():
    result=scale_temperature(np.array([45000,0,30000],dtype=np.uint16))
    assert result[0]==pytest.approx(29.6609)
    assert np.isnan(result[1]) and result[2]<0


def test_scaling_metadata_and_fixed_scope_fail_closed():
    with pytest.raises(AcquisitionInvalid):verify_scaling({})
    for config in [{'gridMeters':30},{'minValidFraction':-1},{'maxStUncertaintyK':float('nan')},{'excludeBoundaryCells':1}]:
        with pytest.raises(AcquisitionInvalid):validate_parameters(config)

def test_native_xml_preserves_exact_json_a01_results_and_rejects_ambiguous_or_hostile_metadata(tmp_path):
    paths,geometry=fixture(tmp_path/'inputs')
    original=paths['mtl.json'].read_bytes()
    json_result,_=process_lst(paths,geometry,{},tmp_path/'json-output')
    native=tmp_path/'MTL.xml'
    raw=b'<LANDSAT_METADATA_FILE><LEVEL2_SURFACE_TEMPERATURE_PARAMETERS><TEMPERATURE_MULT_BAND_ST_B10>0.00341802</TEMPERATURE_MULT_BAND_ST_B10><TEMPERATURE_ADD_BAND_ST_B10>149.0</TEMPERATURE_ADD_BAND_ST_B10></LEVEL2_SURFACE_TEMPERATURE_PARAMETERS></LANDSAT_METADATA_FILE>'
    native.write_bytes(raw)
    xml_paths={k:v for k,v in paths.items() if k!='mtl.json'};xml_paths['mtl.xml']=native
    xml_result,_=process_lst(xml_paths,geometry,{},tmp_path/'xml-output')
    assert xml_result==json_result
    assert (tmp_path/'json-output/grid-cells.json').read_bytes()==(tmp_path/'xml-output/grid-cells.json').read_bytes()
    assert paths['mtl.json'].read_bytes()==original and native.read_bytes()==raw
    with pytest.raises(AcquisitionInvalid):verify_native_mtl({**paths,'mtl.xml':native})
    for invalid in [raw.replace(b'0.00341802',b'1'),raw.replace(b'>149.0<',b'>NaN<'),b'<!DOCTYPE foo [<!ENTITY x "EXPANSION">]>'+raw,
                    b'<broken>',raw.replace(b'</LEVEL2_SURFACE_TEMPERATURE_PARAMETERS>',b'<TEMPERATURE_ADD_BAND_ST_B10>149</TEMPERATURE_ADD_BAND_ST_B10></LEVEL2_SURFACE_TEMPERATURE_PARAMETERS>')]:
        native.write_bytes(invalid)
        with pytest.raises(AcquisitionInvalid):verify_native_mtl(xml_paths)


def test_real_geotiff_area_weighting_and_100m_grid(tmp_path):
    paths,geometry=fixture(tmp_path/'input')
    with rasterio.open(paths['lwir11'],'r+') as dst:
        values=dst.read(1);values[:,1]=46000;dst.write(values,1)
    result,outputs=process_lst(paths,geometry,{},tmp_path/'output')
    assert result['validCells']==1 and result['coverageStatus']=='SUFFICIENT'
    assert result['acceptedGridAreaFraction']==pytest.approx(1,abs=1e-6)
    # The second 30 m column contributes exactly 30% of the 100 m cell.
    assert result['meanSurfaceTemperatureC']==pytest.approx(29.6609+.3*3.41802,abs=1e-4)
    with rasterio.open(outputs[0]) as src:
        assert src.res==(100,100) and src.crs.to_epsg()==32640 and np.isnan(src.nodata)
        assert np.isfinite(src.read(1)).sum()==1
    with rasterio.open(tmp_path/'output/missing-reason.tif') as src:assert (src.read(1)==4).sum()==1
    assert result['reviewStatus']=='PENDING' and result['measurement']=='LAND_SURFACE_TEMPERATURE'


def test_water_coverage_threshold_and_no_urban_water_temperature(tmp_path):
    paths,geometry=fixture(tmp_path/'input',water=True)
    result,_=process_lst(paths,geometry,{'minValidFraction':.7},tmp_path/'accepted')
    assert result['validCells']==1
    records=json.loads((tmp_path/'accepted/grid-cells.json').read_text())
    inside=[r for r in records if r['surfaceTemperatureC'] is not None][0]
    assert inside['waterFraction']==pytest.approx(.3,abs=1e-6)
    result,_=process_lst(paths,geometry,{'minValidFraction':.8},tmp_path/'rejected')
    assert result['validCells']==0 and result['meanSurfaceTemperatureC'] is None
    assert any(r['nullReason']=='INSUFFICIENT_VALID_LAND_COVERAGE' for r in json.loads((tmp_path/'rejected/grid-cells.json').read_text()))


@pytest.mark.parametrize('dn,cloud',[(0,False),(45000,True)])
def test_all_missing_or_cloud_never_becomes_zero_temperature(tmp_path,dn,cloud):
    paths,geometry=fixture(tmp_path/'input',dn=dn,cloud=cloud)
    result,_=process_lst(paths,geometry,{},tmp_path/'output')
    assert result['validCells']==0 and result['minimumSurfaceTemperatureC'] is None
    assert all(r['surfaceTemperatureC'] is None and r['nullReason'] for r in json.loads((tmp_path/'output/grid-cells.json').read_text()))


def test_mixed_boundary_is_excluded_by_default(tmp_path):
    paths,_=fixture(tmp_path/'input')
    geometry=transform_geom('EPSG:32640','EPSG:4326',mapping(box(240000,2709900,240095,2710000)))
    result,_=process_lst(paths,geometry,{},tmp_path/'strict')
    assert result['validCells']==0
    result,_=process_lst(paths,geometry,{'excludeBoundaryCells':False},tmp_path/'explicit')
    assert result['validCells']==1
