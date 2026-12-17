"""Additive native population COG preparation; nearest overviews are display only."""
import hashlib
from pathlib import Path
import numpy as np
import rasterio
from rasterio.shutil import copy as raster_copy
from rio_cogeo.cogeo import cog_validate


def prepare_population_cog(source, target, semantic, heartbeat=lambda: None):
    source, target = Path(source), Path(target)
    if semantic not in ('population_count', 'population_density') or source.resolve() == target.resolve() or target.exists():
        raise ValueError('New native population COG output required')
    with rasterio.Env(GDAL_CACHEMAX=32*1024*1024, GDAL_NUM_THREADS='1'):
        with rasterio.open(source) as original:
            if original.count != 1 or original.crs is None or original.width * original.height > 2500:
                raise ValueError('Bounded georeferenced native population window required')
            heartbeat()
            raster_copy(source, target, driver='COG', BLOCKSIZE=256, COMPRESS='DEFLATE', NUM_THREADS='1',
                        OVERVIEWS='IGNORE_EXISTING', OVERVIEW_COUNT=3, OVERVIEW_RESAMPLING='NEAREST')
            with rasterio.open(target) as result:
                if (result.crs, result.transform, result.shape, result.dtypes) != (original.crs, original.transform, original.shape, original.dtypes):
                    raise ValueError('Population COG grid changed')
                if not np.array_equal(original.read(1), result.read(1)) or not np.array_equal(original.read_masks(1), result.read_masks(1)) or result.tags() != original.tags():
                    raise ValueError('Population COG pixels, masks or lineage changed')
                valid, errors, warnings = cog_validate(str(target), strict=True)
                if not valid:
                    raise ValueError('Population COG structural validation failed')
                check = {'layout': 'COG', 'semantic': semantic, 'overviewResampling': 'NEAREST',
                         'overviewFactors': result.overviews(1), 'crs': str(result.crs), 'resolution': list(result.res),
                         'sourcePixelsUnchanged': True, 'sourceMasksUnchanged': True, 'errors': errors, 'warnings': warnings}
    check.update(sourceSha256=hashlib.sha256(source.read_bytes()).hexdigest(), sha256=hashlib.sha256(target.read_bytes()).hexdigest(), byteSize=target.stat().st_size)
    return check
