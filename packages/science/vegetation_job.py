"""Versioned optical and historical land-cover job, with immutable source lineage."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import hashlib
import json
from pathlib import Path
import tempfile
import rasterio
from acquisition import Acquirer, AcquisitionInvalid, PublicHTTP
from vegetation import process_ndvi
from landcover import process_landcover
from cog import prepare_cog

BASE='https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/'
MAP='map/ESA_WorldCover_10m_2021_v200_N24E054_Map.tif'
LICENSE={'license':'CC-BY-4.0','licenseUrl':'https://creativecommons.org/licenses/by/4.0/',
         'attribution':'ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium',
         'citation':'Zanaga et al. (2022), ESA WorldCover 10 m 2021 v200, doi:10.5281/zenodo.7254221',
         'sourceVintage':2021,'historicalAlignment':False,'studyPeriodInferenceEnabled':False}

def load_original(storage,bucket,project,source,path,heartbeat=lambda:None):
    heartbeat()
    sha=source['sha256'];size=source.get('byte_size',source.get('byteSize'))
    if len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha) or not 0<size<=600*1024*1024:
        raise AcquisitionInvalid('Invalid immutable original identity or size')
    response=storage.get_object(Bucket=bucket,Key=f'projects/{project}/acquired/{sha}')
    count=0;digest=hashlib.sha256()
    with response['Body'] as stream,Path(path).open('wb') as target:
        while chunk:=stream.read(1024*1024):
            heartbeat();count+=len(chunk)
            if count>size:raise AcquisitionInvalid('Original exceeds declared bytes')
            target.write(chunk);digest.update(chunk)
    if count!=size or digest.hexdigest()!=sha:raise AcquisitionInvalid('Original checksum mismatch')

def optical_inputs(storage,bucket,project,inputs,directory,heartbeat=lambda:None):
    if len(inputs)!=3 or {s['asset_name'] for s in inputs}!={'red','nir','scl'}:raise AcquisitionInvalid('Exact optical/QA set required')
    paths={};bands={}
    for source in inputs:
        name=source['asset_name'];path=Path(directory)/name
        load_original(storage,bucket,project,source,path,heartbeat);paths[name]=path
        if name!='scl':
            band=source['metadata']['stacAsset']['raster:bands']
            if len(band)!=1:raise AcquisitionInvalid('Explicit unambiguous band radiometry required')
            bands[name]={k:band[0][k] for k in ['scale','offset','nodata']}
    return paths,bands

def compact_ndvi(records):
    result=[]
    for index,c in enumerate(records):
        x,y=map(int,c['cellId'][1:].split('N'))
        result.append({'id':index+1,'cellId':c['cellId'],'easting':x,'northing':y,'value':c['ndvi'],
                       'nullReason':c['nullReason'],'validFraction':c['validOpticalFraction']})
    return result

class VegetationRunner:
    def __init__(self,storage,bucket,project,heartbeat):
        self.storage,self.bucket,self.project,self.heartbeat=storage,bucket,project,heartbeat;self.progress=0

    def run(self,snapshot):
        writer=Acquirer(self.storage,self.bucket,self.project,self.heartbeat);assets=[]
        with tempfile.TemporaryDirectory(prefix='therma-vegetation-') as temporary:
            root=Path(temporary)
            paths,bands=optical_inputs(self.storage,self.bucket,self.project,snapshot['inputs'],root,self.heartbeat)
            self.progress=15
            summary=process_ndvi(paths,bands,snapshot['geometry'],root/'output',self.heartbeat)
            records=json.loads((root/'output/grid-cells.json').read_text())
            # The fixed connector is deliberately limited to this source tile, not arbitrary URLs.
            from shapely.geometry import box,shape
            if not box(54,24,57,27).covers(shape(snapshot['geometry'])):raise AcquisitionInvalid('AOI exceeds WorldCover connector tile')
            context_path=root/'worldcover-map.tif'
            context=snapshot.get('contextInputs',[])
            if context:
                if len(context)!=1:raise AcquisitionInvalid('Ambiguous WorldCover version')
                load_original(self.storage,self.bucket,self.project,context[0],context_path,self.heartbeat)
                context_metadata=context[0]['metadata']
            else:
                http=PublicHTTP(self.heartbeat)
                try:transfer=http.fetch(BASE+MAP,context_path)
                finally:http.client.close()
                context_metadata={**LICENSE,**transfer,'sourceUrl':BASE+MAP,'assetRole':'ORIGINAL_LAND_COVER',
                                  'evidenceClass':'MODELLED','reviewStatus':'PENDING','independentValidation':'NOT_PERFORMED',
                                  'productManualUrl':BASE+'docs/WorldCover_PUM_V2.0.pdf'}
            context_asset=writer.blob(context_path,'VEGETATION','esa-worldcover-v200-2021','N24E054','worldcover-map.tif',context_metadata)
            assets.append(context_asset);self.progress=35
            cover,cover_cells=process_landcover(context_path,snapshot['geometry'],records,self.heartbeat)
            acquired=snapshot['inputs'][0]['metadata']['acquiredAt']
            summary.update(sourceAcquiredAt=acquired,sourceAcquiredAtDubai=datetime.fromisoformat(acquired.replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Dubai')).isoformat(),
                           dataMode='REAL',evidenceClass='OBSERVED',publicationStatus='REGISTERED_ON_ATOMIC_SUCCESS',
                           landCoverStatus='HISTORICAL_CONTEXT',landCover=cover,
                           geometrySha256=snapshot['geometrySha256'],aoiVersionId=snapshot['aoiVersionId'],
                           sourceHashes={s['asset_name']:s['sha256'] for s in snapshot['inputs']},
                           landCoverSourceSha256=context_asset['sha256'])
            summary['limitations']=[s for s in summary['limitations'] if not s.startswith('This local technical')]+cover['limitations']
            output=root/'output'
            (output/'summary.json').write_text(json.dumps(summary,allow_nan=False,indent=2))
            (output/'land-cover-cells.json').write_text(json.dumps(cover_cells,allow_nan=False))
            with rasterio.open(output/'ndvi.tif','r+') as raster:
                raster.update_tags(publication_status='REGISTERED_ON_ATOMIC_SUCCESS',run_id=snapshot['runId'],
                                   source_acquired_at=acquired,aoi_sha256=snapshot['geometrySha256'],
                                   **{'source_'+name+'_sha256':sha for name,sha in summary['sourceHashes'].items()})
            cog=prepare_cog(output/'ndvi.tif',output/'ndvi-cog.tif','fraction',self.heartbeat)
            for name in ['ndvi.tif','ndvi-cog.tif','grid-cells.json','land-cover-cells.json','summary.json']:
                metadata={'assetRole':'DISPLAY_COG' if name=='ndvi-cog.tif' else 'DERIVED_SCIENTIFIC_OUTPUT',
                          'algorithm':{'id':'VEGETATION','version':'1.0.0'},'unit':'1','dataMode':'REAL',
                          'aoiVersionId':snapshot['aoiVersionId'],'geometrySha256':snapshot['geometrySha256'],
                          'reviewStatus':'PENDING','independentValidation':'NOT_PERFORMED','sourceHashes':summary['sourceHashes'],
                          'landCoverSourceSha256':context_asset['sha256'],'sourceAcquiredAt':acquired}
                if name=='ndvi-cog.tif':metadata['cog']=cog
                assets.append(writer.blob(output/name,'VEGETATION','vegetation-a03-v1',snapshot['runId'],name,metadata))
            self.progress=80
        return {'schemaVersion':1,'dataMode':'REAL','provider':'VEGETATION','evidenceClass':'OBSERVED','reviewStatus':'PENDING',
                'assets':assets,'summary':summary,'gridCells':compact_ndvi(records),'landCoverCells':cover_cells,
                'status':'READY' if summary['acceptedCells'] and cover['acceptedCells'] else 'NO_VALID_OBSERVATIONS',
                'completedAt':datetime.now(timezone.utc).isoformat(),'limitations':summary['limitations']}
