"""Verify actual stored LST pixels and lineage; this is not independent validation."""
import hashlib
import json
import os
from pathlib import Path
import sys
import numpy as np
from rasterio.io import MemoryFile
from therma_runtime import storage_client


def verify(document):
    metadata=document['metadata']
    response=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{document['projectId']}/acquired/{document['sha256']}")
    with response['Body'] as body:raw=body.read(16*1024*1024+1)
    if len(raw)!=document['byteSize'] or hashlib.sha256(raw).hexdigest()!=document['sha256']:
        raise ValueError('Stored output checksum or bounded size mismatch')
    with MemoryFile(raw) as memory,memory.open() as raster:
        values=raster.read(1);finite=values[np.isfinite(values)]
        if raster.crs.to_epsg()!=32640 or raster.res!=(100,100) or not np.isnan(raster.nodata):
            raise ValueError('Output CRS, grid or missing encoding mismatch')
        if raster.tags()['source_sha256']!=metadata['sourceHashes']['lwir11'] or raster.tags()['aoi_sha256']!=metadata['geometrySha256'] or raster.tags()['unit']!='degree_Celsius':
            raise ValueError('Embedded source/geometry/unit lineage mismatch')
        if finite.size!=metadata['validCells'] or abs(float(finite.min())-metadata['minimumSurfaceTemperatureC'])>1e-5 or abs(float(finite.max())-metadata['maximumSurfaceTemperatureC'])>1e-5:
            raise ValueError('Actual pixel statistics disagree with manifest')
        return {'sha256':document['sha256'],'byteSize':len(raw),'crs':str(raster.crs),'resolution':list(raster.res),
                'validCells':int(finite.size),'minimumSurfaceTemperatureC':float(finite.min()),'maximumSurfaceTemperatureC':float(finite.max()),
                'reviewStatus':metadata['reviewStatus'],'scientificValidation':'NOT_PERFORMED'}


if __name__=='__main__':
    print(json.dumps(verify(json.loads(Path(sys.argv[1]).read_text())),indent=2))
