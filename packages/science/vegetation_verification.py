"""Separate technical readback/reproduction gate; never independent scientific validation."""
import json
from pathlib import Path
import tempfile
import numpy as np
import rasterio
from rio_cogeo.cogeo import cog_validate
from vegetation import process_ndvi
from vegetation_job import optical_inputs,load_original,compact_ndvi,BASE,MAP,LICENSE
from landcover import process_landcover
from tile_verification import read_verified

def verify_vegetation(storage,bucket,project,manifest):
    result=manifest['result'];assets={a['asset']:a for a in result['assets']}
    if len(result['assets'])!=6 or set(assets)!={'worldcover-map.tif','ndvi.tif','ndvi-cog.tif','grid-cells.json','land-cover-cells.json','summary.json'}:
        raise ValueError('Exact vegetation source/output set required')
    context=assets['worldcover-map.tif']
    if context['metadata'].get('sourceUrl')!=BASE+MAP or any(context['metadata'].get(k)!=v for k,v in LICENSE.items()):
        raise ValueError('WorldCover licence, vintage or fixed source differs')
    with tempfile.TemporaryDirectory(prefix='therma-verify-vegetation-') as temporary:
        root=Path(temporary)
        paths,bands=optical_inputs(storage,bucket,project,manifest['inputs'],root)
        summary=process_ndvi(paths,bands,manifest['geometry'],root/'reproduced')
        records=json.loads((root/'reproduced/grid-cells.json').read_text())
        published=json.loads(read_verified(storage,bucket,project,assets['grid-cells.json'],4*1024*1024))
        if records!=published or compact_ndvi(records)!=result['gridCells']:raise ValueError('Optical cells differ from reproducible original-byte processing')
        cover_path=root/'worldcover.tif';load_original(storage,bucket,project,context,cover_path)
        cover,cells=process_landcover(cover_path,manifest['geometry'],records)
        if cells!=result['landCoverCells'] or cells!=json.loads(read_verified(storage,bucket,project,assets['land-cover-cells.json'],4*1024*1024)):
            raise ValueError('Land-cover areas differ from original-byte reproduction')
        saved=result['summary']
        for key in ['acceptedCells','aoiCells','qaAreaM2','minimumNdvi','maximumNdvi','acceptedGridAreaFraction','bandRadiometry']:
            if saved[key]!=summary[key]:raise ValueError('Optical summary differs')
        if saved['landCover']!=cover or saved!=json.loads(read_verified(storage,bucket,project,assets['summary.json'],4*1024*1024)):
            raise ValueError('Land-cover summary differs')
        if saved['sourceHashes']!={i['asset_name']:i['sha256'] for i in manifest['inputs']} or saved['landCoverSourceSha256']!=context['sha256'] or saved['geometrySha256']!=manifest['geometrySha256']:
            raise ValueError('Source lineage differs')
        with rasterio.open(root/'reproduced/ndvi.tif') as expected:
            for name in ['ndvi.tif','ndvi-cog.tif']:
                target=root/name;target.write_bytes(read_verified(storage,bucket,project,assets[name],4*1024*1024))
                if name.endswith('-cog.tif') and not cog_validate(str(target),strict=True)[0]:raise ValueError('Invalid NDVI COG')
                with rasterio.open(target) as actual:
                    if (expected.crs,expected.transform,expected.shape,expected.dtypes)!=(actual.crs,actual.transform,actual.shape,actual.dtypes):raise ValueError('Changed optical grid')
                    if not np.array_equal(expected.read(1),actual.read(1),equal_nan=True) or not np.array_equal(expected.read_masks(1),actual.read_masks(1)):raise ValueError('Changed optical pixels/masks')
                    tags=actual.tags()
                    if tags.get('aoi_sha256')!=manifest['geometrySha256'] or tags.get('run_id')!=manifest['runId'] or tags.get('unit')!='1':raise ValueError('Missing raster lineage')
