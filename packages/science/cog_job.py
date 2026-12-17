"""Display preparation from a published LST run; never recompute or replace science."""
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
from acquisition import Acquirer, AcquisitionInvalid
from cog import prepare_cog
from tile_verification import read_verified, compact_cells

SEMANTICS={'surface-temperature-c.tif':'surface_temperature','valid-land-fraction.tif':'fraction','missing-reason.tif':'categorical'}

class COGRunner:
    def __init__(self,storage,bucket,project,heartbeat):
        self.storage,self.bucket,self.project,self.heartbeat=storage,bucket,project,heartbeat
        self.progress=0

    def run(self,snapshot):
        inputs=snapshot['inputs']
        if len(inputs)!=4 or {i['asset_name'] for i in inputs}!=set(SEMANTICS)|{'grid-cells.json'}:
            raise AcquisitionInvalid('One exact published LST raster and cell set required')
        writer=Acquirer(self.storage,self.bucket,self.project,self.heartbeat)
        assets=[];cells=None
        with tempfile.TemporaryDirectory(prefix='therma-cog-') as directory:
            for index,source in enumerate(inputs):
                self.heartbeat()
                raw=read_verified(self.storage,self.bucket,self.project,source,4*1024*1024)
                if source['asset_name']=='grid-cells.json':
                    cells=compact_cells(json.loads(raw));continue
                name=source['asset_name'];path=Path(directory)/name;path.write_bytes(raw)
                output=path.with_name(name.replace('.tif','-cog.tif'))
                check=prepare_cog(path,output,SEMANTICS[name],self.heartbeat)
                metadata={**source['metadata'],'cog':check,'sourceRunId':snapshot['sourceRunId'],
                          'sourceAssetId':source['id'],'sourceAssetSha256':source['sha256'],
                          'assetRole':'DISPLAY_COG','independentValidation':'NOT_PERFORMED'}
                assets.append(writer.blob(output,'COG','lst-display-cog-v1',snapshot['runId'],output.name,metadata))
                self.progress=(index+1)*15
        return {'schemaVersion':1,'dataMode':'REAL','provider':'COG','evidenceClass':'OBSERVED','reviewStatus':'PENDING',
                'sourceRunId':snapshot['sourceRunId'],'assets':assets,'gridCells':cells,'summary':snapshot['sourceSummary'],
                'status':'READY','completedAt':datetime.now(timezone.utc).isoformat(),
                'limitations':['Display overviews only; analysis remains on the unchanged 100 m grid.',
                               'LST is surface skin temperature, not air temperature or UTCI. Independent scientific validation NOT_PERFORMED.']}
