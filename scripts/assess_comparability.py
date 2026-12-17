"""Capture/replay TH-012 evidence without DB writes, thermal processing or approval.

Run from the repository root. --capture-sources requires the existing local stack;
--fetch performs only bounded anonymous public-provider GETs. Offline replay is
the default. Outputs are an audit bundle, never a published scientific run.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'packages/science'))
from comparability_evidence import (assessment, brackets, canonical, capture, captured_json,
                                   native_acquisition, power_series, power_url, station_series,
                                   station_url, verified_bytes)

PROJECT = '1bdc93b0-c696-5843-8a44-a30d7af9987b'
AOI = '6862c7ae-8381-586d-9c82-f9b828eeca1c'
RUN = '25484fa7-e582-47c3-bcff-4f534fb9ff50'
GEOMETRY = '49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124'


def write_new_or_equal(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError('Immutable evidence differs; select a new bundle path')
    else:
        with path.open('xb') as stream:
            stream.write(raw)


def capture_sources(root):
    query = f"""BEGIN READ ONLY;
    SELECT json_build_object(
      'projectId','{PROJECT}', 'aoiVersionId','{AOI}', 'hotspotRunId','{RUN}',
      'geometrySha256', (SELECT geometry_sha256 FROM therma.study_approval WHERE aoi_version_id='{AOI}'),
      'requestPoint',(SELECT ST_AsGeoJSON(ST_Centroid(geom))::json FROM control.aoi_version WHERE id='{AOI}'),
      'manifest',(SELECT manifest FROM control.run_artifact WHERE run_id='{RUN}'),
      'assets',(SELECT json_agg(json_build_object('id',id,'runId',run_id,'itemId',item_id,
        'assetName',asset_name,'sha256',sha256,'byteSize',byte_size,'acquiredAt',metadata->>'acquiredAt',
        'recordedLicense',metadata->>'license')) FROM therma.acquired_asset
        WHERE provider='LANDSAT' AND project_id='{PROJECT}'
        AND asset_name IN ('mtl.json','mtl.xml','stac-item.json')));
    COMMIT;"""
    result = subprocess.run(['docker', 'compose', 'exec', '-T', 'postgres', 'psql', '-U', 'therma', '-d', 'therma', '-Atq'],
                            input=query, text=True, capture_output=True, check=True, cwd=ROOT)
    document = json.loads(result.stdout)
    if (document['geometrySha256'] != GEOMETRY or document['manifest']['aoiVersionId'] != AOI
            or document['manifest']['geometrySha256'] != GEOMETRY):
        raise ValueError('Captured scope differs from approved study')
    write_new_or_equal(root / 'retained-source-snapshot.json', (json.dumps(document, indent=2) + '\n').encode())
    # Existing runtime storage client reads private originals. No keys/URLs are
    # exported; only small MTL and STAC original bytes leave the local container.
    code = '''import sys,json,base64,os,hashlib
from therma_runtime import storage_client
storage=storage_client(); out=[]
for asset in json.load(sys.stdin):
 response=storage.get_object(Bucket=os.environ['S3_BUCKET'],Key='projects/PROJECT/acquired/'+asset['sha256'])
 with response['Body'] as stream: raw=stream.read(1048577)
 if len(raw)!=asset['byteSize'] or hashlib.sha256(raw).hexdigest()!=asset['sha256']: raise ValueError('Original checksum mismatch')
 out.append({'sha256':asset['sha256'],'raw':base64.b64encode(raw).decode()})
print(json.dumps(out))'''.replace('PROJECT', PROJECT)
    result = subprocess.run(['docker', 'compose', 'exec', '-T', 'science-worker', 'python', '-c', code],
                            input=json.dumps(document['assets']), text=True, capture_output=True, check=True, cwd=ROOT)
    for asset in json.loads(result.stdout):
        write_new_or_equal(root / 'originals' / asset['sha256'], base64.b64decode(asset['raw']))


def run(root, fetch=False):
    snapshot_path = root / 'retained-source-snapshot.json'
    snapshot = json.loads(snapshot_path.read_text())
    if snapshot['geometrySha256'] != GEOMETRY or snapshot['projectId'] != PROJECT or snapshot['aoiVersionId'] != AOI:
        raise ValueError('Exact approved study required')
    manifest = snapshot['manifest']
    if manifest['runId'] != RUN or manifest['result']['summary']['referenceKind'] != 'URBAN_RELATIVE':
        raise ValueError('Exact existing exploratory publication required')
    assets = snapshot['assets']
    acquisitions = []
    normalized = []
    lon, lat = snapshot['requestPoint']['coordinates']
    for source in sorted(manifest['sources'], key=lambda s: s['acquiredAt']):
        source = {**source, 'sourceRunId': source['runId']}
        mtls = [a for a in assets if a['itemId'] == source['sceneId'] and a['assetName'] in ('mtl.json', 'mtl.xml')]
        stacs = [a for a in assets if a['itemId'] == source['sceneId'] and a['assetName'] == 'stac-item.json']
        if len(mtls) != 1 or len(stacs) != 1:
            raise ValueError('Unique retained native/STAC metadata required')
        mtl, stac = mtls[0], stacs[0]
        acquisition = native_acquisition(verified_bytes(root / 'originals' / mtl['sha256'], mtl['sha256'], mtl['byteSize']),
                                         mtl, source, json.loads(verified_bytes(root / 'originals' / stac['sha256'], stac['sha256'], stac['byteSize'])))
        acquisition.update(stacAssetId=stac['id'], stacSha256=stac['sha256'],
                           recordedMtlLicense=mtl['recordedLicense'], thermalSourceSha256=source['sourceSha256'],
                           sourceGridSha256=source['gridAsset']['sha256'])
        day = acquisition['nativeAcquiredAt'][:10]
        name = 'power-' + day
        if fetch:
            capture(root, name, power_url(day, lon, lat))
        raw, receipt = captured_json(root, name)
        power = power_series(raw, day)
        acquisition['power'] = {'sourceSha256': receipt['sha256'], 'api': power['api'],
            'variablesAroundAcquisition': {k: {**v, 'records': brackets(v['records'], acquisition['publishedAcquiredAt'], 'timeLabelUtc')}
                                          for k, v in power['variables'].items()}}
        normalized.append({'sourceSha256': receipt['sha256'], 'normalized': power})
        acquisition['stations'] = []
        for station in ('41216099999', '41217099999'):
            name = 'isd-' + station + '-' + day
            if fetch:
                capture(root, name, station_url(day, station))
            raw, receipt = captured_json(root, name)
            data = station_series(raw, day, station)
            normalized.append({'sourceSha256': receipt['sha256'], 'normalized': data})
            acquisition['stations'].append({**data, 'sourceSha256': receipt['sha256'],
                'dayRecordCount': len(data['records']),
                'records': brackets(data['records'], acquisition['publishedAcquiredAt'], 'observedAtUtc')})
        acquisitions.append(acquisition)
    normalized_bytes = (canonical(normalized) + '\n').encode()
    normalized_sha = hashlib.sha256(normalized_bytes).hexdigest()
    write_new_or_equal(root / 'normalized' / (normalized_sha + '.json'), normalized_bytes)
    receipts = [json.loads(path.read_text()) for path in sorted(root.glob('*.retrieval.json'))]
    # Deterministic report: retrieval timestamps live in receipts, not wall-clock recomputation.
    return {'schemaVersion': 1, 'scope': {k: snapshot[k] for k in ('projectId', 'aoiVersionId', 'hotspotRunId', 'geometrySha256', 'requestPoint')},
            'sourceSnapshotSha256': hashlib.sha256(snapshot_path.read_bytes()).hexdigest(),
            'normalizedEvidenceSha256': normalized_sha, 'retrievals': receipts,
            'publishedExploratorySummary': manifest['result']['summary'],
            'acquisitions': acquisitions, 'assessment': assessment(acquisitions, manifest['result']['summary']),
            'limitations': ['Audit bundle only; original published scientific labels and all datasets remain unchanged.',
                'Station-point and coarse model evidence are never 100 m urban-cell measurements.',
                'Hour labels and station reports are shown without interpolation or approved temporal tolerance.',
                'No antecedent window, weather similarity threshold, station height or matching weight was assumed.',
                'NASA POWER is supplementary candidate context; use in the scientific gate requires a documented source decision.',
                'Air observations do not validate radiometric LST; independent scientific validation NOT_PERFORMED.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=ROOT / '.artifacts/TH-012/scientific-blocker')
    parser.add_argument('--capture-sources', action='store_true')
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    args.bundle.mkdir(parents=True, exist_ok=True)
    if args.capture_sources:
        capture_sources(args.bundle)
    document = run(args.bundle, args.fetch)
    write_new_or_equal(args.report, (json.dumps(document, indent=2, allow_nan=False) + '\n').encode())
    print(json.dumps({'report': str(args.report), 'sha256': hashlib.sha256(args.report.read_bytes()).hexdigest(),
                      'acquisitions': len(document['acquisitions']), 'assessment': document['assessment']}))


if __name__ == '__main__':
    main()
