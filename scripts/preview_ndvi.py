"""Read existing verified Sentinel bytes; produce an unpublished local 100 m preview.

No new ingestion, object-store write, catalogue mutation or scientific validation.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import rasterio
from vegetation import process_ndvi
from therma_runtime import storage_client


def preview(document,directory):
    sources=document['assets']
    if len(sources)!=3 or {s['asset_name'] for s in sources}!={'red','nir','scl'}:
        raise ValueError('One exact original red/NIR/SCL product required')
    storage=storage_client();bands={}
    with tempfile.TemporaryDirectory(prefix='therma-optical-originals-') as temporary:
        paths={}
        for source in sources:
            sha=source['sha256']
            if len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha):raise ValueError('Invalid original checksum')
            response=storage.get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{document['projectId']}/acquired/{sha}")
            path=Path(temporary)/source['asset_name'];count=0;digest=hashlib.sha256()
            with response['Body'] as stream,path.open('wb') as target:
                while chunk:=stream.read(1024*1024):
                    count+=len(chunk)
                    if count>source['byte_size'] or count>600*1024*1024:raise ValueError('Original exceeds bounded declared bytes')
                    target.write(chunk);digest.update(chunk)
            if count!=source['byte_size'] or digest.hexdigest()!=sha:raise ValueError('Original checksum mismatch')
            paths[source['asset_name']]=path
            if source['asset_name']!='scl':
                info=source['metadata']['stacAsset']['raster:bands']
                if len(info)!=1:raise ValueError('Unambiguous per-band radiometry required')
                bands[source['asset_name']]={k:info[0][k] for k in ['scale','offset','nodata']}
        summary=process_ndvi(paths,bands,document['geometry'],directory)
    summary.update(projectId=document['projectId'],aoiVersionId=document['aoiVersionId'],geometrySha256=document['geometrySha256'],
                   sourceItemId=document['sourceItemId'],sourceAcquiredAt=sources[0]['metadata']['acquiredAt'],
                   sourceHashes={s['asset_name']:s['sha256'] for s in sources},published=False)
    with rasterio.open(Path(directory)/'ndvi.tif','r+') as raster:
        raster.update_tags(source_red_sha256=summary['sourceHashes']['red'],source_nir_sha256=summary['sourceHashes']['nir'],
                           source_scl_sha256=summary['sourceHashes']['scl'],source_acquired_at=summary['sourceAcquiredAt'],aoi_sha256=summary['geometrySha256'])
    outputs={}
    for name in ['ndvi.tif','grid-cells.json']:
        path=Path(directory)/name
        with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
        outputs[name]={'sha256':sha,'byteSize':path.stat().st_size}
    summary['outputs']=outputs
    (Path(directory)/'summary.json').write_text(json.dumps(summary,allow_nan=False,indent=2))
    return summary


if __name__=='__main__':
    result=preview(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2])
    print(json.dumps(result,allow_nan=False,indent=2))
