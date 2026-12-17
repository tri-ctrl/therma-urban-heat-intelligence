"""A03 1.0.0 foundation: explicit Sentinel radiometry and 100 m NDVI aggregation.

SCL is QA, not a land-cover inventory. NDVI never implies canopy or cooling.
The production vegetation job applies the separate publication and provenance gate.
"""
import contextlib
import math
from pathlib import Path
import json
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from rasterio.warp import transform_geom
from rasterio.windows import Window,from_bounds
from shapely.geometry import shape,box
from acquisition import AcquisitionInvalid

VERSION='1.0.0'
REASONS={0:'VALID_OPTICAL_OBSERVATION',1:'SOURCE_NODATA',2:'SCL_WATER',3:'SCL_INVALID_CLOUD_SHADOW_SNOW_OR_UNCLASSIFIED',
         4:'NEAR_ZERO_DENOMINATOR',5:'OUT_OF_DOMAIN_INDEX',6:'NEGATIVE_REFLECTANCE'}


def reflectance(raw,band):
    if not isinstance(band,dict) or not all(k in band for k in ['scale','offset','nodata']):
        raise AcquisitionInvalid('Explicit source band scale, offset and nodata are required')
    for key in ['scale','offset','nodata']:
        if isinstance(band[key],bool) or not isinstance(band[key],(int,float)) or not math.isfinite(band[key]):
            raise AcquisitionInvalid('Invalid optical radiometry')
    if band['scale']<=0:raise AcquisitionInvalid('Optical scale must be positive')
    values=np.ma.asarray(raw)
    if not np.issubdtype(values.dtype,np.integer):raise AcquisitionInvalid('Expected original integer optical DN; avoid double scaling')
    missing=np.ma.getmaskarray(values)|(np.asarray(values)==band['nodata'])
    scaled=np.asarray(values,dtype=np.float64)*band['scale']+band['offset']
    return np.where(missing,np.nan,scaled)


def ndvi_window(red,nir,scl,red_band,nir_band,epsilon=1e-6):
    if np.ndim(red)!=2 or np.shape(red)!=np.shape(nir) or np.shape(red)!=np.shape(scl) or np.size(red)>512*512:
        raise AcquisitionInvalid('Aligned bounded optical/QA windows required')
    if isinstance(epsilon,bool) or not isinstance(epsilon,(int,float)) or not math.isfinite(epsilon) or not 0<epsilon<=.01:
        raise AcquisitionInvalid('Explicit bounded denominator tolerance required')
    r,n=reflectance(red,red_band),reflectance(nir,nir_band)
    qa=np.ma.asarray(scl);qa_missing=np.ma.getmaskarray(qa)
    reason=np.full(r.shape,3,dtype='uint8');reason[np.isin(qa,[4,5])]=0;reason[np.asarray(qa)==6]=2
    reason[~np.isfinite(r)|~np.isfinite(n)|qa_missing|(np.asarray(qa)==0)]=1
    denominator=n+r
    reason[(reason==0)&((r<0)|(n<0))]=6
    reason[(reason==0)&(np.abs(denominator)<=epsilon)]=4
    values=np.full(r.shape,np.nan,dtype='float64');valid=reason==0
    np.divide(n-r,denominator,out=values,where=valid)
    outside=valid&((values < -1)|(values > 1)|~np.isfinite(values));reason[outside]=5;values[outside]=np.nan
    return values,reason


def process_ndvi(paths,bands,geometry,directory,heartbeat=lambda:None):
    """Exact projected native-pixel overlap; outputs stay on the approved 100 m grid."""
    aoi=shape(transform_geom('EPSG:4326','EPSG:32640',geometry))
    if aoi.is_empty or not aoi.is_valid:raise AcquisitionInvalid('Valid approved AOI required')
    left,bottom,right,top=aoi.bounds
    left,bottom=math.floor(left/100)*100,math.floor(bottom/100)*100
    right,top=math.ceil(right/100)*100,math.ceil(top/100)*100
    width,height=round((right-left)/100),round((top-bottom)/100)
    if not 0<width*height<=2500:raise AcquisitionInvalid('NDVI preview exceeds 2500 analysis cells')
    cells={};areas=np.zeros((height,width),dtype='float64');valid_area=np.zeros_like(areas);weighted=np.zeros_like(areas)
    qa_areas={label:0. for label in REASONS.values()}
    for row in range(height):
        heartbeat()
        for col in range(width):
            cell=box(left+col*100,top-(row+1)*100,left+(col+1)*100,top-row*100).intersection(aoi)
            if not cell.is_empty and cell.area>1e-6:cells[row,col]=cell;areas[row,col]=cell.area
    with contextlib.ExitStack() as stack:
        stack.enter_context(rasterio.Env(GDAL_CACHEMAX=64*1024*1024,GDAL_NUM_THREADS='1'))
        red,nir,scl=[stack.enter_context(rasterio.open(paths[name])) for name in ['red','nir','scl']]
        if red.crs!=rasterio.crs.CRS.from_epsg(32640) or red.count!=1 or nir.count!=1 or red.dtypes[0]!='uint16' or nir.dtypes[0]!='uint16':
            raise AcquisitionInvalid('Expected original Sentinel uint16 in approved projected CRS')
        if (nir.crs,nir.transform,nir.shape)!=(red.crs,red.transform,red.shape) or red.res!=(10,10) or red.transform.b or red.transform.d:
            raise AcquisitionInvalid('Native red/NIR must share a north-up 10 m grid')
        if scl.count!=1 or scl.dtypes[0]!='uint8' or scl.crs!=red.crs or scl.res!=(20,20):
            raise AcquisitionInvalid('Native 20 m categorical SCL required')
        qa=stack.enter_context(WarpedVRT(scl,crs=red.crs,transform=red.transform,width=red.width,height=red.height,resampling=Resampling.nearest,nodata=0))
        requested=from_bounds(*aoi.bounds,transform=red.transform)
        c0,r0=max(0,math.floor(requested.col_off)),max(0,math.floor(requested.row_off))
        c1,r1=min(red.width,math.ceil(requested.col_off+requested.width)),min(red.height,math.ceil(requested.row_off+requested.height))
        if max(0,c1-c0)*max(0,r1-r0)>1000000:raise AcquisitionInvalid('Native optical AOI window exceeds one million pixels')
        for row0 in range(r0,r1,512):
            for col0 in range(c0,c1,512):
                heartbeat();h,w=min(512,r1-row0),min(512,c1-col0);window=Window(col0,row0,w,h)
                values,reasons=ndvi_window(red.read(1,window=window,masked=True),nir.read(1,window=window,masked=True),qa.read(1,window=window,masked=True),bands['red'],bands['nir'])
                for ri in range(h):
                    heartbeat()
                    for ci in range(w):
                        x=red.transform.a*(col0+ci)+red.transform.c;y=red.transform.e*(row0+ri)+red.transform.f;pixel=box(x,y-10,x+10,y)
                        for row in range(max(0,math.floor((top-y)/100)),min(height-1,math.floor((top-y+10-1e-9)/100))+1):
                            for col in range(max(0,math.floor((x-left)/100)),min(width-1,math.floor((x+10-left-1e-9)/100))+1):
                                cell=cells.get((row,col))
                                if cell is None:continue
                                overlap=cell.intersection(pixel).area
                                qa_areas[REASONS[int(reasons[ri,ci])]]+=overlap
                                if reasons[ri,ci]==0:valid_area[row,col]+=overlap;weighted[row,col]+=overlap*values[ri,ci]
    grid=np.full(areas.shape,np.nan,dtype='float32');records=[]
    for (row,col),cell in cells.items():
        coverage=min(1.,max(0.,valid_area[row,col]/areas[row,col]))
        missing='MIXED_AOI_BOUNDARY' if areas[row,col]<10000-1e-4 else 'INSUFFICIENT_VALID_OPTICAL_COVERAGE' if coverage<.7 else None
        if missing is None:grid[row,col]=weighted[row,col]/valid_area[row,col]
        records.append({'cellId':f'E{int(left+col*100)}N{int(top-(row+1)*100)}','ndvi':None if missing else float(grid[row,col]),'nullReason':missing,'validOpticalFraction':coverage})
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    with rasterio.open(directory/'ndvi.tif','w',driver='GTiff',width=width,height=height,count=1,dtype='float32',crs='EPSG:32640',transform=from_origin(left,top,100,100),nodata=np.nan,tiled=True,blockxsize=256,blockysize=256,compress='deflate') as output:
        output.write(grid,1);output.update_tags(algorithm='OPTICAL_NDVI',algorithm_version=VERSION,unit='1',review_status='PENDING',publication_status='UNPUBLISHED_TECHNICAL_PREVIEW')
    summary={'algorithm':{'id':'OPTICAL_NDVI','version':VERSION},'unit':'1','gridMeters':100,'analysisCrs':'EPSG:32640',
             'nativeOpticalMeters':10,'nativeSclMeters':20,'sclResampling':'NEAREST','bandRadiometry':bands,
             'method':'projected-native-NDVI-pixel-area-weighted-mean-v1','minimumValidOpticalFraction':.7,'excludeBoundaryCells':True,
             'aoiCells':len(records),'acceptedCells':int(np.isfinite(grid).sum()),'qaAreaM2':qa_areas,
             'minimumNdvi':float(np.nanmin(grid)) if np.isfinite(grid).any() else None,
             'maximumNdvi':float(np.nanmax(grid)) if np.isfinite(grid).any() else None,
             'summaryMissingReason':None if np.isfinite(grid).any() else 'NO_ACCEPTED_OPTICAL_GRID_CELLS',
             'acceptedGridAreaFraction':float(areas[np.isfinite(grid)].sum()/areas.sum()),
             'reviewStatus':'PENDING','independentValidation':'NOT_PERFORMED','publicationStatus':'UNPUBLISHED_TECHNICAL_PREVIEW',
             'landCoverStatus':'NOT_IMPLEMENTED','canopyFraction':None,'canopyMissingReason':'SUITABLE_CANOPY_DATA_UNAVAILABLE',
             'limitations':['NDVI is a spectral index, not canopy fraction, impervious fraction, cooling or a causal heat driver.',
                            'SCL classes are optical QA, not a validated land-cover inventory. Negative reflectance is explicitly excluded.',
                            'This local technical preview is not a registered scientific run. Land-cover acceptance remains pending.']}
    (directory/'grid-cells.json').write_text(json.dumps(records,allow_nan=False))
    (directory/'summary.json').write_text(json.dumps(summary,allow_nan=False,indent=2))
    return summary
