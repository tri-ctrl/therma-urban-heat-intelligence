"""Bounded A02 jobs over immutable published A01 grids, without thermal reprocessing."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
from shapely.geometry import box, mapping
from shapely.ops import unary_union
from acquisition import Acquirer, AcquisitionInvalid, canonical
from hotspots import analyze, GRID
from tile_verification import read_verified

LIMITATIONS = [
    'Exploratory urban-relative LST persistence; not nonurban SUHI, air temperature or UTCI.',
    'Weather, coastal-distance, elevation and contemporary land-cover comparability are NOT_ESTABLISHED.',
    'Five sampled dates in one summer do not establish long-term climatological persistence.',
    'No causal, cooling, personal heat-risk or operational inference; scientific review PENDING and independent validation NOT_PERFORMED.'
]


def calculate(storage, bucket, project, snapshot, heartbeat=lambda: None):
    sources = snapshot['sources']
    if not 1 <= len(sources) <= 20 or snapshot.get('referenceKind') != 'URBAN_RELATIVE':
        raise AcquisitionInvalid('One to twenty published sources and explicit urban-relative reference required')
    observations = []
    for source in sources:
        heartbeat()
        asset = source['gridAsset']
        metadata = asset['metadata']
        if metadata['geometrySha256'] != snapshot['geometrySha256'] or metadata['aoiVersionId'] != snapshot['aoiVersionId']:
            raise AcquisitionInvalid('Source grid belongs to another approved scope')
        if metadata['unit'] != 'degree_Celsius' or metadata['gridMeters'] != 100 or metadata['analysisCrs'] != GRID['crs'] or metadata['gridOrigin'] != [0, 0]:
            raise AcquisitionInvalid('Source scientific unit or grid differs')
        cells = json.loads(read_verified(storage, bucket, project, asset, 4*1024*1024))
        if not isinstance(cells, list) or not 0 < len(cells) <= 2500:
            raise AcquisitionInvalid('Bounded published source grid required')
        if any((c['surfaceTemperatureC'] is None) != (c['nullReason'] is not None) for c in cells):
            raise AcquisitionInvalid('Source null reasons must be retained')
        observations.append({
            'sourceRunId': source['runId'], 'sceneId': source['sceneId'],
            'sourceSha256': source['sourceSha256'], 'sourceGridSha256': asset['sha256'],
            'sensor': source['sensor'], 'acquiredAt': source['acquiredAt'],
            'geometrySha256': snapshot['geometrySha256'], 'grid': GRID,
            'cellIds': [c['cellId'] for c in cells],
            'cellAreasM2': [c['aoiFraction']*10000 for c in cells],
            'valuesC': [c['surfaceTemperatureC'] for c in cells]})
    observations.sort(key=lambda o: (o['acquiredAt'], o['sceneId'], o['sourceRunId']))
    first = observations[0]
    reference = {'kind': 'URBAN_RELATIVE', 'cellIds': [i for i, v, a in zip(first['cellIds'], first['valuesC'], first['cellAreasM2']) if v is not None and a >= 10000-1e-4]}
    report = analyze(observations, reference, heartbeat=heartbeat)
    report.update(publicationStatus='EXPLORATORY', limitations=LIMITATIONS)
    groups = []
    for members in report['components']:
        heartbeat()
        polygons = []
        for identifier in members:
            x, y = map(int, identifier[1:].split('N'))
            polygons.append(box(x, y, x+100, y+100))
        geom = unary_union(polygons)
        groups.append({'componentId': hashlib.sha256(canonical(members).encode()).hexdigest(),
                       'cellIds': members, 'areaM2': geom.area, 'geometry': mapping(geom)})
    cells = []
    for ordinal, (c, area) in enumerate(zip(report['cells'], first['cellAreasM2']), 1):
        cells.append([ordinal, c['cellId'], c['validObservations'], c['validDates'], c['medianAnomalyK'],
                      c['anomalyIqrK'], c['persistence'], c['nullReason'], c['persistenceInterval95'], area])
    valid_area = sum(c[-1] for c in cells if c[6] is not None)
    summary = {'publicationStatus': 'EXPLORATORY', 'operationalUse': False,
               'referenceKind': 'URBAN_RELATIVE', 'referenceDefinition': 'Fixed full accepted cells from the first chronological source; per-scene median.',
               'referenceCells': len(reference['cellIds']), 'uniqueObservations': report['uniqueObservations'],
               'aoiCells': len(cells), 'cellsWithPersistence': sum(c[6] is not None for c in cells),
               'validPersistenceAreaFraction': valid_area/sum(first['cellAreasM2']), 'componentCount': len(groups),
               'componentCells': sum(len(g['cellIds']) for g in groups), 'config': report['config'],
               'comparabilityStatus': 'PARTIAL', 'weatherComparability': 'NOT_ESTABLISHED',
               'matchedReferenceStatus': 'NOT_APPROVED', 'reviewStatus': 'PENDING',
               'independentValidation': 'NOT_PERFORMED', 'evidenceClass': 'OBSERVED', 'limitations': LIMITATIONS,
               'scenes': [{k: v for k, v in scene.items() if k != 'anomalyK'} for scene in report['scenes']],
               'sourceRunIds': [o['sourceRunId'] for o in observations]}
    return {'summary': summary, 'cells': cells, 'components': groups, 'report': report}


class HotspotRunner:
    def __init__(self, storage, bucket, project, heartbeat):
        self.storage, self.bucket, self.project, self.heartbeat = storage, bucket, project, heartbeat
        self.progress = 0

    def run(self, snapshot):
        result = calculate(self.storage, self.bucket, self.project, snapshot, self.heartbeat)
        self.progress = 70
        with tempfile.TemporaryDirectory(prefix='therma-a02-') as directory:
            path = Path(directory)/'persistence.json'
            path.write_text(canonical(result), encoding='utf-8')
            metadata = {'algorithm': {'id': 'HOTSPOT_PERSISTENCE', 'version': '1.0.0'},
                        'assetRole': 'EXPLORATORY_DERIVED_OUTPUT', 'aoiVersionId': snapshot['aoiVersionId'],
                        'geometrySha256': snapshot['geometrySha256'], 'reviewStatus': 'PENDING',
                        'independentValidation': 'NOT_PERFORMED', 'sourceRunIds': result['summary']['sourceRunIds']}
            writer = Acquirer(self.storage, self.bucket, self.project, self.heartbeat)
            asset = writer.blob(path, 'HOTSPOT', 'hotspot-a02-v1', snapshot['runId'], path.name, metadata)
        self.progress = 80
        return {'schemaVersion': 1, 'dataMode': 'REAL', 'provider': 'HOTSPOT', 'evidenceClass': 'OBSERVED',
                'reviewStatus': 'PENDING', 'assets': [asset], 'summary': result['summary'],
                'cells': result['cells'], 'components': result['components'],
                'status': 'EXPLORATORY' if result['summary']['cellsWithPersistence'] else 'NO_VALID_OBSERVATIONS',
                'completedAt': datetime.now(timezone.utc).isoformat(), 'limitations': LIMITATIONS}


def verify_hotspots(storage, bucket, project, manifest):
    """Separate-process technical reproduction from checksum-verified source grids."""
    expected = calculate(storage, bucket, project, manifest)
    actual = manifest['result']
    for key in ['summary', 'cells', 'components']:
        if canonical(actual[key]) != canonical(expected[key]):
            raise ValueError('A02 staged spatial result differs from reproduced source grids')
    if len(actual['assets']) != 1 or actual['assets'][0]['asset'] != 'persistence.json':
        raise ValueError('Exact A02 artifact set required')
    stored = json.loads(read_verified(storage, bucket, project, actual['assets'][0], 4*1024*1024))
    if canonical(stored) != canonical(expected):
        raise ValueError('A02 stored output differs from technical reproduction')
