"""Read retained published LST cells; emit an unpublished A02 sufficiency report.

No acquisition, thermal recomputation, object-store write or scientific approval.
"""
import json
from pathlib import Path
import sys
from hotspots import analyze

def preview(document,directory):
    observations=document['observations']
    # This alternative is explicitly urban-relative, not an approved nonurban reference.
    first=observations[0]
    reference={'kind':'URBAN_RELATIVE','cellIds':[identifier for identifier,value,area in zip(first['cellIds'],first['valuesC'],first['cellAreasM2']) if value is not None and area>=10000-1e-4]}
    result=analyze(observations,reference)
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    (directory/'preflight.json').write_text(json.dumps(result,allow_nan=False,indent=2))
    summary={'publicationStatus':result['publicationStatus'],'inputRuns':result['inputRuns'],'uniqueObservations':result['uniqueObservations'],
             'referenceKind':reference['kind'],'referenceCells':len(reference['cellIds']),
             'referenceMedianC':result['scenes'][0].get('referenceMedianC'),'sceneValidAreaFraction':result['scenes'][0]['sceneValidFraction'],
             'cells':len(result['cells']),'cellsWithPersistence':sum(c['persistence'] is not None for c in result['cells']),
             'matchedReferenceStatus':'NOT_APPROVED','independentValidation':'NOT_PERFORMED'}
    (directory/'summary.json').write_text(json.dumps(summary,allow_nan=False,indent=2))
    return summary

if __name__=='__main__':print(json.dumps(preview(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2]),allow_nan=False,indent=2))
