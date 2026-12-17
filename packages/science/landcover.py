"""WorldCover v200 categorical areas on the approved grid; historical context only."""
import math
from pathlib import Path
import json
import numpy as np
import rasterio
from rasterio.warp import transform_geom, transform
from rasterio.windows import Window, from_bounds
from shapely.geometry import box, shape, Polygon
from acquisition import AcquisitionInvalid

CLASSES={10:'Tree cover',20:'Shrubland',30:'Grassland',40:'Cropland',50:'Built-up',60:'Bare / sparse vegetation',
         70:'Snow and ice',80:'Permanent water bodies',90:'Herbaceous wetland',95:'Mangroves',100:'Moss and lichen'}

def process_landcover(path,geometry,cell_records,heartbeat=lambda:None):
    aoi=shape(transform_geom('EPSG:4326','EPSG:32640',geometry))
    if not 0<len(cell_records)<=2500:raise AcquisitionInvalid('Bounded approved grid required')
    cells={};areas={};counts={};covered={}
    for record in cell_records:
        identifier=record['cellId'];x,y=map(int,identifier[1:].split('N'));polygon=box(x,y,x+100,y+100).intersection(aoi)
        if polygon.is_empty or polygon.area<=0:raise AcquisitionInvalid('Land-cover cell outside approved AOI')
        cells[x,y]=polygon;areas[x,y]=polygon.area;counts[x,y]={};covered[x,y]=0.
    invalid_area=0.;nodata_area=0.
    with rasterio.Env(GDAL_CACHEMAX=64*1024*1024,GDAL_NUM_THREADS='1'),rasterio.open(path) as src:
        if src.crs!=rasterio.crs.CRS.from_epsg(4326) or src.count!=1 or src.dtypes[0]!='uint8' or src.transform.b or src.transform.d or src.transform.a<=0 or src.transform.e>=0:
            raise AcquisitionInvalid('Original north-up WorldCover uint8 EPSG:4326 Map required')
        if not np.allclose(src.res,[1/12000,1/12000],rtol=0,atol=1e-12):raise AcquisitionInvalid('Unexpected WorldCover native angular sampling')
        requested=from_bounds(*shape(geometry).bounds,transform=src.transform)
        c0,r0=max(0,math.floor(requested.col_off)),max(0,math.floor(requested.row_off))
        c1,r1=min(src.width,math.ceil(requested.col_off+requested.width)),min(src.height,math.ceil(requested.row_off+requested.height))
        if max(0,c1-c0)*max(0,r1-r0)>1000000:raise AcquisitionInvalid('Land-cover AOI exceeds native pixel budget')
        for row0 in range(r0,r1,512):
            for col0 in range(c0,c1,512):
                heartbeat();h,w=min(512,r1-row0),min(512,c1-col0)
                values=src.read(1,window=Window(col0,row0,w,h),masked=True)
                masks=np.ma.getmaskarray(values)
                for ri in range(h):
                    heartbeat()
                    xs=[src.transform.c+src.transform.a*(col0+c) for c in range(w+1)]
                    y=src.transform.f+src.transform.e*(row0+ri)
                    upper=transform(src.crs,'EPSG:32640',xs,[y]*(w+1))
                    lower=transform(src.crs,'EPSG:32640',xs,[y+src.transform.e]*(w+1))
                    for ci in range(w):
                        pixel=Polygon([(upper[0][ci],upper[1][ci]),(upper[0][ci+1],upper[1][ci+1]),
                                       (lower[0][ci+1],lower[1][ci+1]),(lower[0][ci],lower[1][ci])])
                        l,b,r,t=pixel.bounds
                        code=int(values.data[ri,ci]);valid=not masks[ri,ci] and code in CLASSES
                        for e in range(math.floor(l/100)*100,math.floor(r/100)*100+1,100):
                            for n in range(math.floor(b/100)*100,math.floor(t/100)*100+1,100):
                                key=e,n
                                if key not in cells:continue
                                area=cells[key].intersection(pixel).area
                                if area<=0:continue
                                if valid:counts[key][str(code)]=counts[key].get(str(code),0.)+area;covered[key]+=area
                                elif masks[ri,ci] or code==0:nodata_area+=area
                                else:invalid_area+=area
    records=[];totals={str(k):0. for k in CLASSES};accepted=0;accepted_area=0.
    for (x,y),polygon in cells.items():
        valid=min(1.,covered[x,y]/areas[x,y])
        reason='MIXED_AOI_BOUNDARY' if areas[x,y]<10000-1e-4 else 'INSUFFICIENT_LAND_COVER_COVERAGE' if valid<.7 else None
        fractions=None if reason else {k:v/areas[x,y] for k,v in sorted(counts[x,y].items())}
        if reason is None:accepted+=1;accepted_area+=areas[x,y]
        for k,v in counts[x,y].items():totals[k]+=v
        # Fractions use total clipped cell area; missing area never becomes a class.
        records.append([f'E{x}N{y}',valid,reason,fractions])
    total=sum(areas.values());valid_total=sum(covered.values())
    summary={'algorithm':{'id':'WORLDCOVER_AREA','version':'1.0.0'},'evidenceClass':'MODELLED','sourceVintage':2021,
             'sourcePeriod':{'start':'2021-01-01','end':'2021-12-31'},'historicalAlignment':False,
             'studyPeriodInferenceEnabled':False,'nativeResolutionMetersNominal':10,'nativeResolutionDegrees':1/12000,
             'analysisCrs':'EPSG:32640','gridMeters':100,'method':'native-geographic-pixel-projected-footprint-intersection-v1',
             'resampling':'NONE','minimumValidFraction':.7,'fractionDenominator':'TOTAL_CLIPPED_AOI_CELL_AREA',
             'classLabels':{str(k):v for k,v in CLASSES.items()},'aoiCells':len(records),'acceptedCells':accepted,'acceptedGridAreaFraction':accepted_area/total,
             'validClassifiedAreaFraction':min(1.,valid_total/total),'sourceNodataAreaM2':nodata_area,
             'invalidClassAreaM2':invalid_area,'uncoveredAreaM2':max(0.,total-valid_total-nodata_area-invalid_area),
             'classAreaM2':totals,'classFractionOfAoi':{k:v/total for k,v in totals.items()},
             'canopyFraction':None,'canopyMissingReason':'SUITABLE_CANOPY_DATA_UNAVAILABLE',
             'reviewStatus':'PENDING','independentValidation':'NOT_PERFORMED',
             'limitations':['2021 historical classification precedes the approved 2023–2026 summer study; no contemporaneous or change inference.',
                            'Class area is modelled land-cover context, not calibrated canopy or impervious fraction.',
                            'Map nodata, invalid class codes and uncovered area are excluded explicitly; per-pixel classification confidence is not supplied.']}
    return summary,records
