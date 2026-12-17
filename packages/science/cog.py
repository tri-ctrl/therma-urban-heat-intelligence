"""COG preparation 1.0.0; preserve scientific pixels/lineage and use semantic overviews."""
import hashlib
import math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.shutil import copy as raster_copy
from acquisition import AcquisitionInvalid
from rio_cogeo.cogeo import cog_validate


def prepare_cog(source,target,semantic,heartbeat=lambda:None):
    source,target=Path(source),Path(target)
    if source.resolve()==target.resolve() or target.exists():
        raise AcquisitionInvalid('COG output must be a new artifact; preserve the source')
    if semantic not in ['surface_temperature','fraction','categorical']:
        raise AcquisitionInvalid('Explicit continuous or categorical overview semantics required')
    with rasterio.Env(GDAL_CACHEMAX=64*1024*1024,GDAL_NUM_THREADS='1'):
        with rasterio.open(source) as original:
            if original.count!=1 or original.crs is None or original.width*original.height>250000:
                raise AcquisitionInvalid('COG preparation requires a bounded georeferenced derived grid')
            if semantic=='categorical' and not np.issubdtype(np.dtype(original.dtypes[0]),np.integer):
                raise AcquisitionInvalid('Categorical COG requires integer codes')
            levels=min(3,int(math.log2(min(original.width,original.height))))
            resampling='NEAREST' if semantic=='categorical' else 'AVERAGE'
            heartbeat()
            raster_copy(source,target,driver='COG',BLOCKSIZE=256,COMPRESS='DEFLATE',NUM_THREADS='1',
                        OVERVIEWS='IGNORE_EXISTING',OVERVIEW_COUNT=levels,OVERVIEW_RESAMPLING=resampling)
            heartbeat()
            with rasterio.open(target) as result:
                if result.tags(ns='IMAGE_STRUCTURE').get('LAYOUT')!='COG' or len(result.overviews(1))!=levels:
                    raise AcquisitionInvalid('Generated COG layout or overview count does not match')
                if (result.crs,result.transform,result.width,result.height,result.dtypes)!=(original.crs,original.transform,original.width,original.height,original.dtypes):
                    raise AcquisitionInvalid('COG conversion changed grid or data type')
                if any(result.tags().get(k)!=v for k,v in original.tags().items()):
                    raise AcquisitionInvalid('COG conversion lost scientific lineage tags')
                for _,window in original.block_windows(1):
                    heartbeat()
                    if not np.array_equal(original.read(1,window=window),result.read(1,window=window),equal_nan=True):
                        raise AcquisitionInvalid('COG conversion changed full-resolution scientific pixels')
                    if not np.array_equal(original.read_masks(1,window=window),result.read_masks(1,window=window)):
                        raise AcquisitionInvalid('COG conversion changed missing-data masks')
                valid,errors,warnings=cog_validate(str(target),strict=True)
                if not valid:
                    raise AcquisitionInvalid('COG structural validation failed')
                metadata={'algorithm':{'id':'COG_PREPARE','version':'1.0.0'},'layout':'COG','semantic':semantic,
                          'overviewResampling':resampling,'overviewFactors':result.overviews(1),
                          'width':result.width,'height':result.height,'crs':str(result.crs),'resolution':list(result.res),
                          'tags':result.tags(),'sourcePixelsUnchanged':True,'sourceMasksUnchanged':True,
                          'structuralValidation':{'validator':'rio-cogeo/5.4.1','valid':valid,'errors':errors,'warnings':warnings},
                          'validationScope':'Technical COG structure and unchanged pixels; independent scientific validation NOT_PERFORMED'}
    with source.open('rb') as stream: metadata['sourceSha256']=hashlib.file_digest(stream,'sha256').hexdigest()
    with target.open('rb') as stream: metadata['sha256']=hashlib.file_digest(stream,'sha256').hexdigest()
    metadata['byteSize']=target.stat().st_size
    return metadata
