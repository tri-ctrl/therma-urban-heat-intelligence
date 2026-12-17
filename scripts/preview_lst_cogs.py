"""Local unpublished COG preparation acceptance using verified REAL LST outputs.

Reads existing project-scoped private objects and creates new local files only.
No catalogue write, publication, geometry change or scientific validation occurs.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
from cog import prepare_cog
from therma_runtime import storage_client


def preview(document,directory):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    reports=[]
    for asset in document['assets']:
        semantic={'surface-temperature-c.tif':'surface_temperature','valid-land-fraction.tif':'fraction','missing-reason.tif':'categorical'}[asset['asset']]
        original=directory/asset['asset'];target=directory/('cog-'+asset['asset'])
        response=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=f"projects/{document['projectId']}/acquired/{asset['sha256']}")
        digest,count=hashlib.sha256(),0
        with response['Body'] as stream,original.open('wb') as output:
            while chunk:=stream.read(65536):
                count+=len(chunk);digest.update(chunk);output.write(chunk)
                if count>asset['byteSize'] or count>16*1024*1024:raise ValueError('Preview source exceeds declared limit')
        if count!=asset['byteSize'] or digest.hexdigest()!=asset['sha256']:raise ValueError('Preview source checksum failed')
        report=prepare_cog(original,target,semantic)
        report.update(projectId=document['projectId'],runId=document['runId'],sourceAsset=asset['asset'],published=False)
        reports.append(report)
    (directory/'cog-preview.json').write_text(json.dumps(reports,indent=2))
    return reports


if __name__=='__main__':
    reports=preview(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2])
    print(json.dumps([{'sourceAsset':r['sourceAsset'],'layout':r['layout'],'overviews':r['overviewFactors'],
                       'resampling':r['overviewResampling'],'sha256':r['sha256'],'byteSize':r['byteSize'],
                       'sourcePixelsUnchanged':r['sourcePixelsUnchanged'],'published':r['published']} for r in reports],indent=2))
