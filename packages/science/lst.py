"""A01 1.0.0: raw Landsat C2 L2SP DN to area-weighted 100 m surface temperature.

No air-temperature, comfort, reference anomaly or scientific validation inference.
"""
import json
import math
from pathlib import Path
import platform
import xml.etree.ElementTree as ET
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform_geom, transform
from rasterio.windows import Window, from_bounds
from shapely.geometry import shape, Polygon, box
from acquisition import AcquisitionInvalid, landsat_valid

VERSION='1.0.0'
SCALE=.00341802
OFFSET=149.


def scale_temperature(dn):
    values=np.asarray(dn)
    return np.where(values==0,np.nan,values.astype(np.float64)*SCALE+OFFSET-273.15)


def validate_parameters(config):
    defaults={'minValidFraction':.7,'maxStUncertaintyK':3.,'minCloudDistanceKm':1.,'excludeBoundaryCells':True}
    if not isinstance(config,dict) or set(config)-set(defaults):
        raise AcquisitionInvalid('Unsupported LST parameter; approved CRS/grid cannot change')
    defaults.update(config)
    if type(defaults['excludeBoundaryCells']) is not bool:
        raise AcquisitionInvalid('Boundary policy must be explicit boolean')
    for key,maximum in [('minValidFraction',1),('maxStUncertaintyK',100),('minCloudDistanceKm',100)]:
        value=defaults[key]
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=maximum:
            raise AcquisitionInvalid('Invalid LST QA parameter')
    return defaults


def verify_scaling(metadata):
    try:
        parameters=metadata['LANDSAT_METADATA_FILE']['LEVEL2_SURFACE_TEMPERATURE_PARAMETERS']
        if not math.isclose(float(parameters['TEMPERATURE_MULT_BAND_ST_B10']),SCALE,rel_tol=0,abs_tol=1e-10) or not math.isclose(float(parameters['TEMPERATURE_ADD_BAND_ST_B10']),OFFSET,rel_tol=0,abs_tol=1e-8):
            raise ValueError()
    except (KeyError,TypeError,ValueError):
        raise AcquisitionInvalid('Original MTL does not confirm approved Collection 2 ST scaling') from None


def verify_native_mtl(paths):
    names=set(paths)&{'mtl.json','mtl.xml'}
    if len(names)!=1:raise AcquisitionInvalid('One unambiguous original MTL JSON or XML required')
    name=next(iter(names));path=Path(paths[name])
    if not 0<path.stat().st_size<=1024*1024:raise AcquisitionInvalid('Native MTL exceeds metadata byte limit')
    raw=path.read_bytes()
    try:
        if name=='mtl.json':metadata=json.loads(raw)
        else:
            text=raw.decode('utf-8-sig')
            if '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper() or '\x00' in text:raise ValueError()
            root=ET.fromstring(text)
            groups=root.findall('./LEVEL2_SURFACE_TEMPERATURE_PARAMETERS')
            if root.tag!='LANDSAT_METADATA_FILE' or len(groups)!=1:raise ValueError()
            values={}
            for key in ['TEMPERATURE_MULT_BAND_ST_B10','TEMPERATURE_ADD_BAND_ST_B10']:
                matches=groups[0].findall(key)
                if len(matches)!=1 or matches[0].text is None:raise ValueError()
                values[key]=matches[0].text
            metadata={'LANDSAT_METADATA_FILE':{'LEVEL2_SURFACE_TEMPERATURE_PARAMETERS':values}}
        verify_scaling(metadata)
    except (ValueError,TypeError,ET.ParseError):
        raise AcquisitionInvalid('Original MTL does not confirm approved Collection 2 ST scaling') from None


def process_lst(paths,geometry,config,directory,heartbeat=lambda:None):
    import contextlib
    config=validate_parameters(config)
    verify_native_mtl(paths)
    aoi=shape(transform_geom('EPSG:4326','EPSG:32640',geometry))
    if not aoi.is_valid or aoi.is_empty:
        raise AcquisitionInvalid('Approved AOI is not valid in analysis CRS')
    left,bottom,right,top=aoi.bounds
    left,bottom=math.floor(left/100)*100,math.floor(bottom/100)*100
    right,top=math.ceil(right/100)*100,math.ceil(top/100)*100
    width,height=int(round((right-left)/100)),int(round((top-bottom)/100))
    if width*height>250000 or width<1 or height<1:
        raise AcquisitionInvalid('LST grid exceeds the bounded 250000-cell run limit')
    grid=from_origin(left,top,100,100)
    area=np.zeros((height,width),dtype=np.float64)
    valid_area=np.zeros_like(area);water_area=np.zeros_like(area);weighted=np.zeros_like(area)
    cells={}
    for row in range(height):
        for col in range(width):
            cell=box(left+col*100,top-(row+1)*100,left+(col+1)*100,top-row*100).intersection(aoi)
            if not cell.is_empty and cell.area>1e-6:
                cells[(row,col)]=cell;area[row,col]=cell.area
    with contextlib.ExitStack() as stack:
        stack.enter_context(rasterio.Env(GDAL_CACHEMAX=64*1024*1024,GDAL_NUM_THREADS='1'))
        sources={name:stack.enter_context(rasterio.open(paths[name])) for name in ['lwir11','qa_pixel','qa_radsat','qa','cdist']}
        source=sources['lwir11']
        if source.dtypes[0]!='uint16' or source.count!=1 or source.crs is None:
            raise AcquisitionInvalid('Expected raw single-band uint16 Landsat ST DN')
        if any((s.crs,s.transform,s.width,s.height)!=(source.crs,source.transform,source.width,source.height) for s in sources.values()):
            raise AcquisitionInvalid('All native Landsat QA inputs must share the thermal delivery grid')
        native=shape(transform_geom('EPSG:4326',source.crs,geometry))
        requested=from_bounds(*native.bounds,transform=source.transform)
        c0,r0=math.floor(requested.col_off),math.floor(requested.row_off)
        c1,r1=math.ceil(requested.col_off+requested.width),math.ceil(requested.row_off+requested.height)
        if (c1-c0)*(r1-r0)>10000000:
            raise AcquisitionInvalid('Native AOI window exceeds processing quota')
        for row0 in range(r0,r1,512):
            for col0 in range(c0,c1,512):
                heartbeat()
                h,w=min(512,r1-row0),min(512,c1-col0)
                window=Window(col0,row0,w,h)
                arrays={name:s.read(1,window=window,boundless=True,fill_value=0) for name,s in sources.items()}
                valid,water=landsat_valid(arrays['lwir11'],arrays['qa_pixel'],arrays['qa_radsat'],arrays['qa'],arrays['cdist'],config)
                temp=scale_temperature(arrays['lwir11'])
                rr,cc=np.meshgrid(np.arange(row0,row0+h+1),np.arange(col0,col0+w+1),indexing='ij')
                xx=source.transform.a*cc+source.transform.b*rr+source.transform.c
                yy=source.transform.d*cc+source.transform.e*rr+source.transform.f
                x,y=transform(source.crs,'EPSG:32640',xx.ravel().tolist(),yy.ravel().tolist())
                x=np.asarray(x).reshape(xx.shape);y=np.asarray(y).reshape(yy.shape)
                for ri in range(h):
                    heartbeat()
                    for ci in range(w):
                        if not valid[ri,ci] and not water[ri,ci]:
                            continue
                        polygon=Polygon([(x[ri,ci],y[ri,ci]),(x[ri,ci+1],y[ri,ci+1]),(x[ri+1,ci+1],y[ri+1,ci+1]),(x[ri+1,ci],y[ri+1,ci])])
                        xmin,ymin,xmax,ymax=polygon.bounds
                        for row in range(max(0,math.floor((top-ymax)/100)),min(height-1,math.floor((top-ymin)/100))+1):
                            for col in range(max(0,math.floor((xmin-left)/100)),min(width-1,math.floor((xmax-left)/100))+1):
                                cell=cells.get((row,col))
                                if cell is None: continue
                                overlap=cell.intersection(polygon).area
                                if water[ri,ci]: water_area[row,col]+=overlap
                                elif valid[ri,ci]:
                                    valid_area[row,col]+=overlap;weighted[row,col]+=overlap*temp[ri,ci]
        native_crs=str(source.crs);delivery=list(source.res)
    temperature=np.full(area.shape,np.nan,dtype=np.float32)
    fraction=np.full(area.shape,np.nan,dtype=np.float32)
    reason=np.zeros(area.shape,dtype=np.uint8)
    records=[]
    for (row,col),cell in cells.items():
        coverage=min(1.,max(0.,valid_area[row,col]/area[row,col]))
        water=min(1.,max(0.,water_area[row,col]/area[row,col]))
        fraction[row,col]=coverage
        missing=None
        if config['excludeBoundaryCells'] and area[row,col]<10000-1e-4:
            missing='MIXED_AOI_BOUNDARY';reason[row,col]=1
        elif valid_area[row,col]<=1e-6:
            missing='NO_VALID_LAND_OBSERVATION';reason[row,col]=2
        elif coverage+1e-9<config['minValidFraction']:
            missing='INSUFFICIENT_VALID_LAND_COVERAGE';reason[row,col]=3
        else:
            reason[row,col]=4
            temperature[row,col]=weighted[row,col]/valid_area[row,col]
        records.append({'cellId':f'E{int(left+col*100)}N{int(top-(row+1)*100)}','row':row,'col':col,
                        'surfaceTemperatureC':None if missing else float(temperature[row,col]),'nullReason':missing,
                        'validLandFraction':coverage,'waterFraction':water,'aoiFraction':area[row,col]/10000})
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    profile={'driver':'GTiff','height':height,'width':width,'count':1,'crs':'EPSG:32640','transform':grid,'tiled':True,'blockxsize':256,'blockysize':256,'compress':'deflate'}
    outputs=[]
    for name,values,nodata in [('surface-temperature-c.tif',temperature,np.nan),('valid-land-fraction.tif',fraction,np.nan),('missing-reason.tif',reason,0)]:
        path=directory/name
        with rasterio.open(path,'w',**profile,dtype=str(values.dtype),nodata=nodata) as target:
            target.write(values,1)
            target.update_tags(measurement='LAND_SURFACE_TEMPERATURE' if name.startswith('surface') else 'QUALITY',algorithm='A01',algorithm_version=VERSION,review_status='PENDING',native_thermal_sampling_m='100',delivery_sampling_m=str(delivery))
        outputs.append(path)
    records_path=directory/'grid-cells.json';records_path.write_text(json.dumps(records,allow_nan=False));outputs.append(records_path)
    finite=temperature[np.isfinite(temperature)]
    result={'algorithm':{'id':'LANDSAT_LST','version':VERSION},'measurement':'LAND_SURFACE_TEMPERATURE','unit':'degree_Celsius',
            'evidenceClass':'OBSERVED','reviewStatus':'PENDING','gridMeters':100,'analysisCrs':'EPSG:32640','gridOrigin':[0,0],
            'nativeThermalSamplingMeters':100,'nativeDeliveryResolution':delivery,'nativeCrs':native_crs,
            'method':'projected-native-pixel-polygon-intersection-area-weighted-v1','scale':SCALE,'offsetKelvin':OFFSET,'celsiusOffset':-273.15,
            'config':config,'aoiCells':len(records),'validCells':int(finite.size),
            'aoiAreaM2':float(area.sum()),'acceptedObservationAreaM2':float(valid_area[np.isfinite(temperature)].sum()),
            'acceptedGridAreaFraction':float(area[np.isfinite(temperature)].sum()/area.sum()),
            'qaValidLandAreaFraction':min(1.,float(valid_area.sum()/area.sum())),
            'waterAreaFraction':min(1.,float(water_area.sum()/area.sum())),
            'coverageStatus':'SUFFICIENT' if float(area[np.isfinite(temperature)].sum()/area.sum())+1e-9>=config['minValidFraction'] else 'INSUFFICIENT',
            'meanSurfaceTemperatureC':float(np.average(finite.astype(np.float64),weights=valid_area[np.isfinite(temperature)])) if finite.size else None,
            'minimumSurfaceTemperatureC':float(finite.min()) if finite.size else None,'maximumSurfaceTemperatureC':float(finite.max()) if finite.size else None,
            'nullReason':None if finite.size else 'NO_VALID_GRID_CELLS',
            'missingReasonCodes':{'0':'OUTSIDE_AOI','1':'MIXED_AOI_BOUNDARY','2':'NO_VALID_LAND_OBSERVATION','3':'INSUFFICIENT_VALID_LAND_COVERAGE','4':'VALID_LAND_OBSERVATION'},
            'nodataEncoding':'IEEE_NAN_FOR_FLOAT_RASTERS; JSON_NULL_WITH_REASON',
            'software':{'python':platform.python_version(),'rasterio':rasterio.__version__,'gdal':rasterio.__gdal_version__,'numpy':np.__version__},
            'limitations':['Surface skin temperature at overpass, not air temperature or UTCI.',
                           '100 m native thermal sampling; 30 m delivery pixels are not independent thermal observations.',
                           'QA water is excluded; historical shoreline/reclamation uncertainty can remain within the approved coastline.',
                           'Mixed AOI boundary cells are excluded by default; interior mixed land/water pixels remain uncertain.',
                           'No matched reference, persistence, causal effect, cooling estimate or independent scientific validation.']}
    summary=directory/'lst-summary.json';summary.write_text(json.dumps(result,allow_nan=False,indent=2));outputs.append(summary)
    return result,outputs
