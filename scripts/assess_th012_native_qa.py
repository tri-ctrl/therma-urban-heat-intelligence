"""New unpublished QA sensitivity from retained originals, never a production job.

--capture reads existing private S3 bytes using the existing local worker role;
it never contacts providers. Subsequent replay uses verified local bytes/results.
The 5 km cloud exclusion is a literature-motivated stress test, not an approved
Landsat-9 or Al Reem acceptance threshold (Laraby & Schott 2018, Landsat 7).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'packages/science'))
from assess_th012_science import AUDIT, BUNDLE, POLICY, assess, write_equal
from comparability_evidence import verified_bytes
from hotspots import analyze
from lst import process_lst


def retained_download(storage, asset, path):
    size, sha = asset['byteSize'], asset['sha256']
    if not 0 < size <= 128*1024*1024:
        raise ValueError('Retained native source exceeds bounded disk budget')
    if path.exists():
        hasher = hashlib.sha256()
        with path.open('rb') as stream:
            while chunk := stream.read(65536):
                hasher.update(chunk)
        if path.stat().st_size != size or hasher.hexdigest() != sha:
            raise ValueError('Cached native original corrupted')
        return
    response = storage.get_object(Bucket=os.environ['S3_BUCKET'],
                                  Key='projects/1bdc93b0-c696-5843-8a44-a30d7af9987b/acquired/' + sha)
    hasher, count = hashlib.sha256(), 0
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            with response['Body'] as body:
                while chunk := body.read(65536):
                    count += len(chunk)
                    if count > size:
                        raise ValueError('Native source exceeds declared bytes')
                    hasher.update(chunk)
                    stream.write(chunk)
            if count != size or hasher.hexdigest() != sha:
                raise ValueError('Native original size/hash mismatch')
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            if temporary.exists():
                temporary.unlink()


def run(capture=False, recompute=False):
    snapshot = json.loads(verified_bytes(BUNDLE / 'retained-source-snapshot.json',
                                         json.loads((ROOT / 'docs/validation/TH-012-comparability-evidence.json').read_text())['sourceSnapshotSha256']))
    originals = AUDIT / 'native-originals'
    candidate_root = AUDIT / 'native-qa-candidates'
    candidate_root.mkdir(exist_ok=True)
    sources = sorted(snapshot['manifest']['sources'], key=lambda s: s['acquiredAt'])
    index = json.loads((AUDIT / 'native-source-index.json').read_text())
    index = {a['sha256']: a for a in index}
    policy = json.loads(POLICY.read_text())
    assessment, observations = assess(policy)
    candidate_observations, profiles = [], []
    storage = None
    if capture:
        from therma_runtime import storage_client
        storage = storage_client()
        originals.mkdir(exist_ok=True)
    for source, observation in zip(sources, observations):
        paths, evidence = {}, []
        for name, sha in source['gridAsset']['metadata']['sourceHashes'].items():
            asset = index[sha]
            if asset['assetName'] != name or asset['itemId'] != source['sceneId']:
                raise ValueError('Original QA identity differs from published source lineage')
            path = originals / sha
            if capture or recompute:
                if recompute and not path.exists():
                    raise ValueError('Offline recomputation requires retained native originals')
                retained_download(storage, asset, path)
            paths[name] = path
            evidence.append({'assetName': name, 'sha256': sha, 'byteSize': asset['byteSize']})
        config = {**source['gridAsset']['metadata']['config'], 'minCloudDistanceKm': 5.}
        folder = candidate_root / source['sceneId']
        if capture and not (folder / 'receipt.json').exists():
            folder.mkdir(exist_ok=True)
            summary, _ = process_lst(paths, snapshot['manifest']['geometry'], config, folder)
            grid = folder / 'grid-cells.json'
            write_equal(folder / 'receipt.json', {'sceneId': source['sceneId'], 'config': config,
                                                 'gridSha256': hashlib.sha256(grid.read_bytes()).hexdigest(),
                                                 'sourceEvidence': evidence, 'summary': summary})
        receipt = json.loads((folder / 'receipt.json').read_text())
        if receipt['sceneId'] != source['sceneId'] or receipt['config'] != config or receipt['sourceEvidence'] != evidence:
            raise ValueError('Candidate scope/config/source receipt differs')
        cells = json.loads(verified_bytes(folder / 'grid-cells.json', receipt['gridSha256']))
        if recompute:
            with tempfile.TemporaryDirectory(prefix='therma-th012-qa-') as directory:
                summary, _ = process_lst(paths, snapshot['manifest']['geometry'], config, directory)
                reproduced = Path(directory) / 'grid-cells.json'
                if hashlib.sha256(reproduced.read_bytes()).hexdigest() != receipt['gridSha256'] or summary != receipt['summary']:
                    raise ValueError('Candidate differs from native original QA/temperature reproduction')
        if [c['cellId'] for c in cells] != observation['cellIds']:
            raise ValueError('QA sensitivity changed the approved grid')
        candidate_observations.append({**observation, 'valuesC': [c['surfaceTemperatureC'] for c in cells]})
        profiles.append(receipt)
    reference_ids = [i for i,v,a in zip(observations[0]['cellIds'], observations[0]['valuesC'], observations[0]['cellAreasM2'])
                     if v is not None and a >= 10000-1e-4]
    reference = {'kind': 'URBAN_RELATIVE', 'cellIds': reference_ids}
    baseline, candidate = [analyze(o, reference) for o in (observations, candidate_observations)]
    before = {i for group in baseline['components'] for i in group}
    after = {i for group in candidate['components'] for i in group}
    valid = [i for i,c in enumerate(candidate['cells']) if c['persistence'] is not None]
    return {'algorithm': {'id': 'TH012_S_NATIVE_QA_SENSITIVITY', 'version': '1.0.0'},
            'status': 'UNPUBLISHED_RESEARCH_CANDIDATE', 'scientificAcceptanceAllowed': False,
            'policySha256': assessment['policySha256'], 'evidenceSha256': assessment['evidenceSha256'],
            'baselineMinimumCloudDistanceKm': 1., 'candidateMinimumCloudDistanceKm': 5.,
            'literatureBasis': 'Laraby & Schott 2018, 10.1016/j.rse.2018.06.026; Landsat 7 validation, not an Al Reem Landsat 9 guarantee',
            'retainedOriginalBytes': sum(a['byteSize'] for a in index.values()),
            'profiles': profiles, 'candidateResult': candidate,
            'cellsWithPersistence': len(valid),
            'validAreaFraction': sum(observations[0]['cellAreasM2'][i] for i in valid)/sum(observations[0]['cellAreasM2']),
            'componentCells': len(after), 'componentCount': len(candidate['components']),
            'changedPersistenceCells': sum(a['persistence'] != b['persistence'] for a,b in zip(baseline['cells'], candidate['cells'])),
            'componentCellJaccardVsBaseline': len(before & after)/len(before | after) if before | after else None,
            'limitations': ['Cloud-distance candidate is new local research output; published source grids and A02 are unchanged.',
                            'Source-study atmospheric transmission condition was not transferred or established here.',
                            'Unchanged support under a stricter cloud buffer does not establish meteorological comparability.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', action='store_true')
    parser.add_argument('--recompute', action='store_true', help='Offline native QA recomputation; no storage/provider calls')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run(args.capture, args.recompute)
    write_equal(args.output, result)
    print(json.dumps({k: result[k] for k in ('cellsWithPersistence', 'componentCount', 'componentCells', 'changedPersistenceCells', 'scientificAcceptanceAllowed')}))
