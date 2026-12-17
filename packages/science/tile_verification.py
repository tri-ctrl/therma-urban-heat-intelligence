"""Independent storage/readback checks before fenced atomic tile registration."""
import hashlib
import json
import re
from pathlib import Path
import tempfile
import numpy as np
import rasterio
from rio_cogeo.cogeo import cog_validate


def read_verified(storage,bucket,project,asset,limit):
    sha=asset['sha256'];expected=asset.get('byte_size',asset.get('byteSize'))
    if not re.fullmatch('[0-9a-f]{64}',sha) or not 0<expected<=limit:
        raise ValueError('Tile input exceeds immutable byte limits')
    response=storage.get_object(Bucket=bucket,Key=f'projects/{project}/acquired/{sha}')
    data=bytearray()
    with response['Body'] as stream:
        while chunk:=stream.read(65536):
            data.extend(chunk)
            if len(data)>expected:raise ValueError('Tile input exceeds declared bytes')
    if len(data)!=expected or hashlib.sha256(data).hexdigest()!=sha:
        raise ValueError('Tile input checksum mismatch')
    return bytes(data)


def compact_cells(records):
    if not isinstance(records,list) or not 0<len(records)<=2500:
        raise ValueError('Tile cell count exceeds publication limit')
    result=[];seen=set()
    for i,c in enumerate(records):
        match=re.fullmatch(r'E(-?\d+)N(-?\d+)',c['cellId'])
        if not match or c['cellId'] in seen:raise ValueError('Invalid stable grid cell ID')
        seen.add(c['cellId']);x,y=map(int,match.groups())
        result.append({'id':i+1,'cellId':c['cellId'],'easting':x,'northing':y,
                       'value':c['surfaceTemperatureC'],'nullReason':c['nullReason'],
                       'validFraction':c['validLandFraction']})
    return result


def verify_tiles(storage,bucket,project,manifest):
    inputs={i['asset_name']:i for i in manifest['inputs']}
    cells=compact_cells(json.loads(read_verified(storage,bucket,project,inputs['grid-cells.json'],4*1024*1024)))
    if cells!=manifest['result']['gridCells']:raise ValueError('Published cells differ from scientific source')
    outputs=manifest['result']['assets']
    if len(outputs)!=3 or {a['asset'] for a in outputs}!={'surface-temperature-c-cog.tif','valid-land-fraction-cog.tif','missing-reason-cog.tif'}:
        raise ValueError('Exact COG output set required')
    with tempfile.TemporaryDirectory(prefix='therma-verify-cog-') as directory:
        for index,asset in enumerate(outputs):
            source=inputs[asset['asset'].replace('-cog.tif','.tif')]
            paths=[Path(directory)/f'{index}-{k}.tif' for k in ['original','cog']]
            for path,record in zip(paths,[source,asset]):path.write_bytes(read_verified(storage,bucket,project,record,4*1024*1024))
            valid,errors,warnings=cog_validate(str(paths[1]),strict=True)
            if not valid:raise ValueError('COG structure invalid')
            with rasterio.open(paths[0]) as original,rasterio.open(paths[1]) as cog:
                if original.width*original.height>250000 or original.count!=1:raise ValueError('Unbounded COG source')
                if (original.crs,original.transform,original.shape,original.dtypes)!=(cog.crs,cog.transform,cog.shape,cog.dtypes):raise ValueError('Changed COG grid')
                if not cog.overviews(1):raise ValueError('Missing COG overviews')
                if any(cog.tags().get(k)!=v for k,v in original.tags().items()):raise ValueError('Changed COG lineage')
                if not np.array_equal(original.read(1),cog.read(1),equal_nan=True) or not np.array_equal(original.read_masks(1),cog.read_masks(1)):
                    raise ValueError('Changed scientific COG pixels or masks')
