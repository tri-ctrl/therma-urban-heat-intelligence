"""SYNTHETIC protocol fixtures: immutable lineage, reproduction and corruption gates."""
from copy import deepcopy
import hashlib
import io
import json
import pytest
from acquisition import canonical, AcquisitionInvalid
from hotspot_job import calculate, verify_hotspots
from test_hotspots import fixture

class Storage:
    def __init__(self): self.blobs = {}
    def get_object(self, Bucket, Key): return {'Body': io.BytesIO(self.blobs[Key])}

def inputs():
    observations, _ = fixture(); storage = Storage(); sources = []
    for i, o in enumerate(observations):
        cells = [{'cellId': identifier, 'aoiFraction': 1., 'surfaceTemperatureC': value, 'nullReason': None, 'validLandFraction': 1.} for identifier, value in zip(o['cellIds'], o['valuesC'])]
        raw = canonical(cells).encode(); sha = hashlib.sha256(raw).hexdigest(); storage.blobs['projects/p/acquired/'+sha] = raw
        metadata = {'geometrySha256': 'a'*64, 'aoiVersionId': 'aoi', 'unit': 'degree_Celsius', 'gridMeters': 100, 'analysisCrs': 'EPSG:32640', 'gridOrigin': [0, 0]}
        sources.append({'runId': 'run'+str(i), 'sceneId': o['sceneId'], 'sensor': o['sensor'], 'acquiredAt': o['acquiredAt'], 'sourceSha256': o['sourceSha256'],
                        'gridAsset': {'sha256': sha, 'byteSize': len(raw), 'metadata': metadata}})
    return storage, {'sources': sources, 'referenceKind': 'URBAN_RELATIVE', 'geometrySha256': 'a'*64, 'aoiVersionId': 'aoi'}

def test_reproduction_lineage_counts_components_and_corruption():
    storage, snapshot = inputs(); expected = calculate(storage, 'b', 'p', snapshot)
    assert expected['summary']['cellsWithPersistence'] == 33
    assert expected['summary']['weatherComparability'] == 'NOT_ESTABLISHED'
    assert expected['summary']['componentCells'] == 3
    assert expected['components'][0]['areaM2'] == 30000
    assert expected['summary']['sourceRunIds'] == ['run'+str(i) for i in range(5)]
    raw = canonical(expected).encode(); sha = hashlib.sha256(raw).hexdigest(); storage.blobs['projects/p/acquired/'+sha] = raw
    result = {k: expected[k] for k in ['summary', 'cells', 'components']}
    result['assets'] = [{'asset': 'persistence.json', 'sha256': sha, 'byteSize': len(raw)}]
    manifest = {**snapshot, 'result': result}
    verify_hotspots(storage, 'b', 'p', manifest)
    for key in ['cells', 'components', 'summary']:
        bad = deepcopy(manifest)
        if key == 'cells': bad['result'][key][0][6] = 1.
        elif key == 'components': bad['result'][key][0]['areaM2'] = 1.
        else: bad['result'][key]['weatherComparability'] = 'ESTABLISHED'
        with pytest.raises(ValueError, match='reproduced'): verify_hotspots(storage, 'b', 'p', bad)
    storage.blobs['projects/p/acquired/'+sha] = raw+b' '
    with pytest.raises(ValueError): verify_hotspots(storage, 'b', 'p', manifest)

def test_matched_reference_source_checksum_and_cancellation_fail_closed():
    storage, snapshot = inputs()
    bad = deepcopy(snapshot); bad['referenceKind'] = 'APPROVED_MATCHED'
    with pytest.raises(AcquisitionInvalid): calculate(storage, 'b', 'p', bad)
    def cancelled(): raise RuntimeError('cancelled')
    with pytest.raises(RuntimeError, match='cancelled'): calculate(storage, 'b', 'p', snapshot, cancelled)
    sha = snapshot['sources'][0]['gridAsset']['sha256']; storage.blobs['projects/p/acquired/'+sha] = b'[]'
    with pytest.raises(ValueError): calculate(storage, 'b', 'p', snapshot)
