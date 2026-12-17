"""Leased A01 runner: verified project-scoped originals and derived artefacts."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo
import rasterio
from acquisition import Acquirer,AcquisitionInvalid,canonical
from lst import process_lst


class LSTRunner:
    def __init__(self,storage,bucket,project,heartbeat):
        self.storage,self.bucket,self.project,self.heartbeat=storage,bucket,project,heartbeat
        self.progress=0

    def run(self,snapshot):
        originals=snapshot['inputs']
        required={'lwir11','qa_pixel','qa_radsat','qa','cdist'}
        names={s['asset_name'] for s in originals}
        if len(originals)!=6 or not required.issubset(names) or len(names&{'mtl.json','mtl.xml'})!=1:
            raise AcquisitionInvalid('LST requires one exact thermal/QA/MTL set')
        with tempfile.TemporaryDirectory(prefix='therma-lst-') as temporary:
            root=Path(temporary);paths={}
            for index,source in enumerate(originals):
                digest,size=hashlib.sha256(),0
                sha=source['sha256']
                if len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha):
                    raise AcquisitionInvalid('Invalid input checksum')
                response=self.storage.get_object(Bucket=self.bucket,Key=f'projects/{self.project}/acquired/{sha}')
                path=root/source['asset_name']
                with response['Body'] as body,path.open('wb') as target:
                    while chunk:=body.read(1024*1024):
                        self.heartbeat();size+=len(chunk);digest.update(chunk);target.write(chunk)
                        if size>source['byte_size'] or size>600*1024*1024:
                            raise AcquisitionInvalid('LST original exceeds declared bytes')
                if size!=source['byte_size'] or digest.hexdigest()!=sha:
                    raise AcquisitionInvalid('LST original checksum mismatch')
                paths[source['asset_name']]=path;self.progress=(index+1)*5
            thermal=next(s for s in originals if s['asset_name']=='lwir11')
            bands=thermal['metadata'].get('stacAsset',{}).get('raster:bands',[])
            if len(bands)!=1 or bands[0].get('scale')!=.00341802 or bands[0].get('offset')!=149 or bands[0].get('unit')!='kelvin':
                raise AcquisitionInvalid('STAC and MTL scaling/unit must agree before LST processing')
            summary,files=process_lst(paths,snapshot['geometry'],snapshot['config'],root/'output',self.heartbeat)
            summary['sourceAcquiredAt']=thermal['metadata']['acquiredAt']
            summary['sourceAcquiredAtDubai']=datetime.fromisoformat(summary['sourceAcquiredAt'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Dubai')).isoformat()
            # Persist the full method/QA/source metadata with every derived output.
            metadata={**summary,'assetRole':'DERIVED_SCIENTIFIC_OUTPUT','dataMode':'REAL',
                      'aoiVersionId':snapshot['aoiVersionId'],'geometrySha256':snapshot['geometrySha256'],
                      'sourceHashes':{s['asset_name']:s['sha256'] for s in originals}}
            item=snapshot['sourceItemId']+'-'+hashlib.sha256(canonical(snapshot['config']).encode()).hexdigest()[:16]
            (root/'output/lst-summary.json').write_text(json.dumps(metadata,allow_nan=False,indent=2))
            writer=Acquirer(self.storage,self.bucket,self.project,self.heartbeat)
            assets=[]
            for index,path in enumerate(files):
                asset_metadata=dict(metadata)
                if path.name=='valid-land-fraction.tif': asset_metadata.update(measurement='VALID_LAND_AREA_FRACTION',unit='1')
                elif path.name=='missing-reason.tif': asset_metadata.update(measurement='MISSING_REASON_CODE',unit='class')
                if path.suffix=='.tif':
                    with rasterio.open(path,'r+') as raster:
                        raster.update_tags(source_sha256=thermal['sha256'],aoi_sha256=snapshot['geometrySha256'],run_id=snapshot['runId'],source_acquired_at=summary['sourceAcquiredAt'],unit=asset_metadata['unit'])
                assets.append(writer.blob(path,'LANDSAT_LST','landsat-lst-a01-v1',item,path.name,asset_metadata))
                self.progress=30+(index+1)*5
        return {'schemaVersion':1,'adapterVersion':'1.0.0','dataMode':'REAL','evidenceClass':'OBSERVED','reviewStatus':'PENDING',
                'provider':'LANDSAT_LST','assets':assets,'observations':[summary],
                'status':('READY' if summary['coverageStatus']=='SUFFICIENT' else 'PARTIAL') if summary['validCells'] else 'NO_VALID_OBSERVATIONS','config':summary['config'],
                'completedAt':datetime.now(timezone.utc).isoformat(),'limitations':summary['limitations']}
