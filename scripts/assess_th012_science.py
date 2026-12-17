"""Offline, reproducible TH-012-S assessment of checksum-verified retained evidence.

No provider requests, DB writes, scientific approvals or production result changes.
Run in the native worker test image for the existing NumPy/A02 dependencies.
"""
import argparse
from collections import Counter
import itertools
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'packages/science'))
from comparability_evidence import utc, verified_bytes
from comparability_policy import digest, evaluate, evaluate_group, complete_link_subsets
from assess_comparability import run as replay

BUNDLE = ROOT / '.artifacts/TH-012/scientific-blocker'
POLICY = ROOT / 'docs/science/policies/therma-comparability-v1.0.0.json'
AUDIT = ROOT / '.artifacts/TH-012-S'


def finite(values):
    return [v for v in values if v is not None and not isinstance(v, bool) and math.isfinite(v)]


def capture_inputs():
    """Idempotent reads of existing local catalogue/private grid bytes, no providers."""
    import base64
    reference_report = json.loads((ROOT / 'docs/validation/TH-012-comparability-evidence.json').read_text())
    snapshot = json.loads(verified_bytes(BUNDLE / 'retained-source-snapshot.json', reference_report['sourceSnapshotSha256']))
    sources = snapshot['manifest']['sources']
    hashes = sorted({v for s in sources for v in s['gridAsset']['metadata']['sourceHashes'].values()})
    if len(hashes) != 30 or any(len(v) != 64 or any(c not in '0123456789abcdef' for c in v) for v in hashes):
        raise ValueError('Exact retained source hashes required')
    query = ("BEGIN READ ONLY; SELECT json_agg(json_build_object('sha256',sha256,'byteSize',byte_size,"
             "'assetName',asset_name,'runId',run_id,'itemId',item_id) ORDER BY sha256) FROM therma.acquired_asset "
             "WHERE project_id='1bdc93b0-c696-5843-8a44-a30d7af9987b' AND sha256 IN ("
             + ','.join("'" + h + "'" for h in hashes) + '); COMMIT;')
    result = subprocess.run(['docker', 'compose', 'exec', '-T', 'postgres', 'psql', '-v', 'ON_ERROR_STOP=1',
                             '-U', 'therma', '-d', 'therma', '-Atq'], input=query, capture_output=True,
                            text=True, check=True, cwd=ROOT)
    index = json.loads(result.stdout)
    if len(index) != len(hashes) or sorted(a['sha256'] for a in index) != hashes:
        raise ValueError('Live retained native source catalogue differs')
    AUDIT.mkdir(exist_ok=True)
    index_path = AUDIT / 'native-source-index.json'
    if index_path.exists():
        if sorted(json.loads(index_path.read_text()), key=lambda a: a['sha256']) != index:
            raise ValueError('Native source catalogue changed')
    else:
        write_equal(index_path, index)
    code = '''import sys,json,os,base64
from therma_runtime import storage_client
from tile_verification import read_verified
storage=storage_client();out=[]
for asset in json.load(sys.stdin):
 raw=read_verified(storage,os.environ['S3_BUCKET'],'1bdc93b0-c696-5843-8a44-a30d7af9987b',asset,4194304)
 out.append({'sha256':asset['sha256'],'raw':base64.b64encode(raw).decode()})
print(json.dumps(out))'''
    result = subprocess.run(['docker', 'compose', 'exec', '-T', 'science-worker', 'python', '-c', code],
                            input=json.dumps([s['gridAsset'] for s in sources]), capture_output=True,
                            text=True, check=True, cwd=ROOT)
    (AUDIT / 'grids').mkdir(exist_ok=True)
    for asset in json.loads(result.stdout):
        raw = base64.b64decode(asset['raw'])
        path = AUDIT / 'grids' / asset['sha256']
        if path.exists() and path.read_bytes() != raw:
            raise ValueError('Immutable retained grid changed')
        if not path.exists():
            with path.open('xb') as stream:
                stream.write(raw)


def bounds(values):
    values = finite(values)
    return [min(values), max(values)] if values else None


def circular_difference(a, b):
    return abs((a - b + 180) % 360 - 180)


def envelope_difference(a, b, circular=False):
    if a is None or b is None:
        return None
    return max((circular_difference(x, y) if circular else abs(x-y)) for x in a for y in b)


def station_profile(station):
    records = station['records']
    variables = {}
    for name in ('airTemperature', 'dewPoint', 'windSpeed', 'windDirection'):
        # This envelope preserves duplicate/report-time variation. It is NOT an
        # approved representative overpass estimate or an interpolated value.
        usable = [r[name]['value'] for r in records if r[name]['providerQualityCode'] in {'0', '1', '4', '5'}]
        variables[name] = {'range': bounds(usable), 'unit': records[0][name]['unit'],
                           'nullReason': None if finite(usable) else 'PROVIDER_MISSING_OR_PROVISIONAL_QC_EXCLUDED',
                           'qualityCodes': sorted({r[name]['providerQualityCode'] for r in records}),
                           'provisionalQC': '0,1,4,5 only; reviewer acceptance pending'}
        if name == 'windDirection':
            variables[name]['directions'] = sorted(set(finite(usable)))
            if not variables[name]['directions']:
                variables[name]['directions'] = None
            variables[name]['range'] = None
            variables[name]['rangeNullReason'] = 'CIRCULAR_VARIABLE_SEE_DIRECTIONS'
    return {'stationId': station['stationId'], 'sourceSha256': station['sourceSha256'],
            'dayRecordCount': station['dayRecordCount'],
            'maximumBracketOffsetSeconds': max(abs(r['labelOffsetSeconds']) for r in records),
            'actualOffsetsSeconds': sorted({r['labelOffsetSeconds'] for r in records}),
            'duplicateReportsRetained': len(records) - len({r['observedAtUtc'] for r in records}),
            'variables': variables, 'sourceRecords': records,
            'sensorHeightsMeters': None, 'sensorHeightsNullReason': 'NOT_PROVIDED_IN_SERVICE_RESPONSE',
            'representativeness': 'NOT_ESTABLISHED'}


def load_evidence(bundle=BUNDLE, audit=AUDIT):
    report = replay(bundle)
    stored = json.loads((ROOT / 'docs/validation/TH-012-comparability-evidence.json').read_text())
    if report != stored:
        raise ValueError('Retained raw provider evidence differs from original report')
    snapshot_raw = verified_bytes(bundle / 'retained-source-snapshot.json', report['sourceSnapshotSha256'])
    snapshot = json.loads(snapshot_raw)
    normalized = json.loads(verified_bytes(bundle / 'normalized' / (report['normalizedEvidenceSha256'] + '.json'),
                                          report['normalizedEvidenceSha256']))
    station_count = sum(len(n['normalized']['records']) for n in normalized if 'stationId' in n['normalized'])
    power_count = sum(len(v['records']) for n in normalized for v in n['normalized'].get('variables', {}).values())
    if station_count != 324 or power_count != 840:
        raise ValueError('Actual retained source counts changed')
    sources = {s['sceneId']: s for s in snapshot['manifest']['sources']}
    profiles, observations = [], []
    for acquisition in report['acquisitions']:
        source = sources[acquisition['sceneId']]
        asset = source['gridAsset']
        cells = json.loads(verified_bytes(audit / 'grids' / asset['sha256'], asset['sha256'], asset['byteSize']))
        if not isinstance(cells, list) or not 1 <= len(cells) <= 2500:
            raise ValueError('Unbounded grid')
        if any((c['surfaceTemperatureC'] is None) != (c['nullReason'] is not None) for c in cells):
            raise ValueError('Missing values must retain original reasons')
        meta = asset['metadata']
        observation = {'sourceRunId': source['runId'], 'sceneId': source['sceneId'],
                       'sourceSha256': source['sourceSha256'], 'sourceGridSha256': asset['sha256'],
                       'sensor': source['sensor'], 'acquiredAt': source['acquiredAt'],
                       'geometrySha256': snapshot['geometrySha256'],
                       'grid': {'crs': meta['analysisCrs'], 'meters': meta['gridMeters'],
                                'originEasting': meta['gridOrigin'][0], 'originNorthing': meta['gridOrigin'][1]},
                       'cellIds': [c['cellId'] for c in cells], 'cellAreasM2': [c['aoiFraction']*10000 for c in cells],
                       'valuesC': [c['surfaceTemperatureC'] for c in cells]}
        if observations and any(observation[k] != observations[0][k] for k in ('grid', 'cellIds', 'cellAreasM2', 'geometrySha256')):
            raise ValueError('Source grids do not match')
        observations.append(observation)
        values = finite(observation['valuesC'])
        full = [c for c in cells if c['aoiFraction'] >= 1-1e-8]
        computed_coverage = math.fsum(c['aoiFraction'] for c in cells if c['surfaceTemperatureC'] is not None)/math.fsum(c['aoiFraction'] for c in cells)
        if not math.isclose(computed_coverage, meta['acceptedGridAreaFraction'], rel_tol=0, abs_tol=1e-12):
            raise ValueError('Original area coverage differs from retained source grid')
        profile = {**acquisition, 'stations': [station_profile(s) for s in acquisition['stations']],
                   'gridEvidence': {'sourceGridSha256': asset['sha256'], 'sourceHashes': meta['sourceHashes'],
                                    'config': meta['config'], 'cells': len(cells), 'validCells': len(values),
                                    'missingReasons': dict(Counter(c['nullReason'] for c in cells if c['nullReason'])),
                                    'validAreaFraction': meta['acceptedGridAreaFraction'],
                                    'minimumC': min(values), 'medianC': statistics.median(values), 'maximumC': max(values),
                                    'validLandFractionRange': bounds([c['validLandFraction'] for c in cells]),
                                    'referenceCells': len(full), 'referenceValidFraction': sum(c['surfaceTemperatureC'] is not None for c in full)/len(full)},
                   'referenceStability': 'FIXED_MEMBERSHIP; physical contemporary stability NOT_ESTABLISHED',
                   'proposedResult': 'INSUFFICIENT_EVIDENCE', 'result': 'PENDING_REVIEW',
                   'missingEvidence': ['Qualified source/QA/siting/time/weather/antecedent decisions',
                                       'Contemporary surface stability assessment',
                                       'Nonurban land-cover/elevation/coastal matching if matched inference selected'],
                   'uncertainty': ['ST_QA is product uncertainty, not a local independent accuracy guarantee.',
                                   'Station bracket/report envelopes are temporal/source variation, not confidence intervals.',
                                   'No per-cell joint retrieval/reference error covariance is established.']}
        profiles.append(profile)
    return report, profiles, observations, {'stationReports': station_count, 'hourlyBackgroundValues': power_count}


def metric(value, unit):
    return {'value': value, 'unit': unit,
            'nullReason': 'REQUIRED_EVIDENCE_OR_APPROVAL_NOT_ESTABLISHED' if value is None else None}


def assess(policy, bundle=BUNDLE, audit=AUDIT):
    original, profiles, observations, counts = load_evidence(bundle, audit)
    evidence_sha = digest({'originalReport': original, 'profiles': profiles})
    actual_scope = {**policy['scope'], **{k: original['scope'][k] for k in
                                        ('projectId', 'aoiVersionId', 'geometrySha256')},
                    'studyWindow': 'June-September 2023-2026', 'referenceKind': 'URBAN_RELATIVE'}
    pairs = []
    for a, b in itertools.combinations(profiles, 2):
        station_deltas = {}
        for x, y in zip(a['stations'], b['stations']):
            if x['stationId'] != y['stationId']:
                raise ValueError('Station identity changed between acquisitions')
            differences = {}
            for name in ('airTemperature', 'dewPoint', 'windSpeed', 'windDirection'):
                key = 'directions' if name == 'windDirection' else 'range'
                differences[name] = envelope_difference(x['variables'][name][key] or None,
                                                        y['variables'][name][key] or None,
                                                        name == 'windDirection')
            station_deltas[x['stationId']] = differences
        def maximum_station(name):
            values = [v[name] for v in station_deltas.values()]
            return None if any(v is None for v in values) else max(values)
        def clock_seconds(stamp):
            d = utc(stamp)
            return d.hour*3600 + d.minute*60 + d.second + d.microsecond/1e6
        power_deltas = {}
        for name in a['power']['variablesAroundAcquisition']:
            x, y = [p['power']['variablesAroundAcquisition'][name] for p in (a, b)]
            power_deltas[name] = envelope_difference(bounds([r['value'] for r in x['records']]),
                                                      bounds([r['value'] for r in y['records']]), name == 'WD10M')
        metrics = {'sameSensor': metric(a['sensor'] == b['sensor'], 'boolean'),
                   'sameGrid': metric(True, 'boolean'), 'sameProduct': metric(True, 'boolean'),
                   'minimumSceneCoverage': metric(min(p['gridEvidence']['validAreaFraction'] for p in (a,b)), 'fraction'),
                   'clockDifferenceSeconds': metric(abs(clock_seconds(a['nativeAcquiredAt'])-clock_seconds(b['nativeAcquiredAt'])), 's'),
                   'solarElevationDifference': metric(abs(a['solarElevationDegrees']-b['solarElevationDegrees']), 'degree'),
                   'maximumStationOffsetSeconds': metric(max(s['maximumBracketOffsetSeconds'] for p in (a,b) for s in p['stations']), 's'),
                   'sourceDecisionApproved': metric(None, 'boolean'),
                   'airTemperatureDifference': metric(maximum_station('airTemperature'), 'degree_Celsius'),
                   'dewPointDifference': metric(maximum_station('dewPoint'), 'degree_Celsius'),
                   'windSpeedDifference': metric(maximum_station('windSpeed'), 'm/s'),
                   'windDirectionDifference': metric(maximum_station('windDirection'), 'degree'),
                   'shortwaveDifference': metric(power_deltas['ALLSKY_SFC_SW_DWN'], 'Wh/m^2'),
                   'antecedentConditionsEstablished': metric(None, 'boolean'),
                   'minimumReferenceCells': metric(min(p['gridEvidence']['referenceCells'] for p in (a,b)), 'cells'),
                   'minimumReferenceCoverage': metric(min(p['gridEvidence']['referenceValidFraction'] for p in (a,b)), 'fraction'),
                   'referenceStabilityEstablished': metric(None, 'boolean'),
                   'uniqueDatasetDates': metric(len({p['nativeAcquiredAt'][:10] for p in profiles}), 'dates'),
                   'uncertaintyReviewed': metric(None, 'boolean')}
        pairs.append({'sceneIds': [a['sceneId'], b['sceneId']],
                      'scope': actual_scope,
                      'dates': [a['nativeAcquiredAt'][:10], b['nativeAcquiredAt'][:10]],
                      'stationEnvelopeDifferences': station_deltas, 'powerEnvelopeDifferences': power_deltas,
                      'solarAzimuthDifferenceDegrees': abs(a['solarAzimuthDegrees']-b['solarAzimuthDegrees']),
                      'metrics': metrics, 'assessment': evaluate(policy, metrics, actual_scope, evidence_sha)})
    proposed_groups = complete_link_subsets([p['sceneId'] for p in profiles], pairs)
    return {'algorithm': {'id': 'TH012_S_ASSESSMENT', 'version': '1.0.0'}, 'policy': policy,
            'policySha256': digest(policy), 'evidenceSha256': evidence_sha, 'counts': counts,
            'originalReportSha256': digest(original), 'normalizedEvidenceSha256': original['normalizedEvidenceSha256'],
            'sourceSnapshotSha256': original['sourceSnapshotSha256'],
            'scope': policy['scope'], 'acquisitions': profiles, 'pairs': pairs,
            'groupAssessment': evaluate_group(policy, profiles, pairs, evidence_sha),
            'proposedCompleteLinkSubsets': proposed_groups, 'approvedSubset': None,
            'approvedSubsetNullReason': 'NO_APPROVED_COMPLETE_POLICY_AND_QUALIFIED_ACQUISITION_REVIEW',
            'scientificallyComparableScenes': None, 'reviewStatus': 'PENDING_REVIEW',
            'scientificAcceptanceAllowed': False, 'restrictedReleaseAllowed': False,
            'independentValidation': 'NOT_PERFORMED',
            'qualifiedReviewOnlyBlocker': False,
            'remainingEvidence': ['Station instrument heights/siting/coastal representativeness not established',
                                  'Antecedent wetness/irrigation and accepted temporal windows not established',
                                  'Physical surface stability not established from contemporary evidence',
                                  'Contemporary nonurban/elevation/coastal matching absent if genuine matched reference selected',
                                  'ERA5-Land licensed evidence conditional on reviewer source decision']}, observations


def sensitivity(assessment, observations):
    import numpy as np
    from hotspots import analyze, components
    first = observations[0]
    reference_ids = [i for i, v, area in zip(first['cellIds'], first['valuesC'], first['cellAreasM2'])
                     if v is not None and area >= 10000-1e-4]
    reference = {'kind': 'URBAN_RELATIVE', 'cellIds': reference_ids}
    baseline = analyze(observations, reference)
    published = json.loads((ROOT / '.artifacts/TH-012/five-scene-preflight/preflight.json').read_text())
    if any(baseline[k] != published[k] for k in ('cells', 'scenes', 'components', 'config', 'reference')):
        raise ValueError('Retained source grids do not reproduce unchanged A02 preview')
    base_hot = {c for group in baseline['components'] for c in group}
    base_p = [c['persistence'] for c in baseline['cells']]
    def summarize(selected, ref_ids=reference_ids):
        # Analyze enforces unchanged >=5 temporal observations. A smaller group
        # returns explicit nulls, never a relaxed persistence denominator.
        result = analyze(selected, {'kind': 'URBAN_RELATIVE', 'cellIds': ref_ids})
        hot = {c for group in result['components'] for c in group}
        values = [c['persistence'] for c in result['cells']]
        valid = [i for i, v in enumerate(values) if v is not None]
        changes = [abs(a-b) for a,b in zip(values,base_p) if a is not None and b is not None]
        return {'acquisitions': [s['acquiredAt'][:10] for s in selected],
                'validObservationCountRange': bounds([c['validObservations'] for c in result['cells']]),
                'cellsWithPersistence': len(valid), 'validAreaFraction': sum(first['cellAreasM2'][i] for i in valid)/sum(first['cellAreasM2']),
                'componentCount': len(result['components']), 'componentCells': len(hot),
                'components': result['components'],
                'componentCellJaccardVsBaseline': len(hot & base_hot)/len(hot | base_hot) if hot | base_hot else None,
                'changedPersistenceCells': sum(a != b for a,b in zip(values,base_p)),
                'maximumAbsolutePersistenceChange': max(changes) if changes else None,
                'referenceMedianC': [s.get('referenceMedianC') for s in result['scenes']],
                'referenceCells': len(ref_ids), 'persistenceByCell': values,
                'minimumObservationRequirement': 5, 'scientificAcceptanceAllowed': False}
    cases = [{'id': 'UNCHANGED_A02_REPRODUCTION', **summarize(observations)}]
    for index, source in enumerate(observations):
        cases.append({'id': 'LEAVE_OUT_' + source['acquiredAt'][:10],
                      **summarize([s for j,s in enumerate(observations) if j != index])})
    # Fixed directional half-support stress tests: no claimed matched surface,
    # no selection on temperature, and no scan for a most favourable baseline.
    coords = {i: tuple(map(int, i[1:].split('N'))) for i in reference_ids}
    for axis, name in ((0, 'EASTING'), (1, 'NORTHING')):
        mid = statistics.median([c[axis] for c in coords.values()])
        for side in ('LOW', 'HIGH'):
            ids = [i for i,c in coords.items() if (c[axis] <= mid if side == 'LOW' else c[axis] > mid)]
            cases.append({'id': 'REFERENCE_' + name + '_' + side, 'coordinateSplitMeters': mid,
                          **summarize(observations, ids)})
    # A01 accepts native ST_QA <=3 K. Opposite hypothetical retrieval/reference
    # shifts give +/-6 K as a stress scenario, NOT a bound on actual error,
    # statistical interval, proposed acceptance threshold or validation.
    envelope_cases = []
    for delta in (-6., 6.):
        matrix = np.array([[np.nan if v is None else v + delta for v in s['anomalyK']] for s in baseline['scenes']])
        counts = np.isfinite(matrix).sum(axis=0)
        values = [float((matrix[:,i] >= 3).sum()/counts[i]) if counts[i] >= 5 else None for i in range(len(counts))]
        groups = components(first['cellIds'], [v is not None and v >= .6 for v in values])
        envelope_cases.append({'anomalyPerturbationK': delta, 'basis': '2 x inherited 3 K native QA ceiling; correlated worst-case stress only',
                               'evidenceClass': 'SYNTHETIC', 'syntheticMode': True,
                               'use': 'HYPOTHETICAL_PERTURBATION_OF_OBSERVED_INPUTS_ONLY',
                               'componentCount': len(groups), 'componentCells': sum(map(len,groups)),
                               'changedPersistenceCells': sum(a != b for a,b in zip(values,base_p)),
                               'persistenceByCell': values, 'scientificAcceptanceAllowed': False})
    # Exhaust every observed pair-distance breakpoint for each metric separately.
    # These are empirical diagnostics, not literature-derived weather tolerances.
    weather = []
    ids = [s['sceneId'] for s in observations]
    for key in ('airTemperatureDifference', 'dewPointDifference', 'windSpeedDifference',
                'windDirectionDifference', 'shortwaveDifference', 'solarElevationDifference'):
        distances = [p['metrics'][key]['value'] for p in assessment['pairs']]
        for limit in sorted(set(finite(distances))):
            pairs = [{'sceneIds': p['sceneIds'], 'assessment': {'proposedResult': 'COMPARABLE' if
                      p['metrics'][key]['value'] is not None and p['metrics'][key]['value'] <= limit else 'NOT_COMPARABLE'}}
                     for p in assessment['pairs']]
            groups = complete_link_subsets(ids, pairs)
            size = max(map(len, groups), default=1)
            weather.append({'metric': key, 'diagnosticMaximum': limit,
                            'unit': assessment['pairs'][0]['metrics'][key]['unit'],
                            'otherWeatherDimensions': 'IGNORED_FOR_ONE_FACTOR_DIAGNOSTIC',
                            'largestCompleteLinkSubsetSize': size, 'maximalSubsets': groups,
                            'eligiblePersistenceCells': 708 if size >= 5 else 0,
                            'persistenceNullReason': None if size >= 5 else 'FEWER_THAN_FIVE_DATES',
                            'scientificAcceptanceAllowed': False})
    return {'algorithm': {'id': 'TH012_S_SENSITIVITY', 'version': '1.0.0'},
            'policySha256': assessment['policySha256'], 'evidenceSha256': assessment['evidenceSha256'],
            'status': 'UNPUBLISHED_RESEARCH_CANDIDATES', 'scientificAcceptanceAllowed': False,
            'cellIds': first['cellIds'], 'baselineAndReferenceCases': cases,
            'retrievalUncertaintyStressCases': envelope_cases, 'weatherBreakpointDiagnostics': weather,
            'qaThresholdSensitivity': {'status': 'SEPARATE_RETAINED_NATIVE_QA_ASSESSMENT',
                                       'report': 'native-qa-assessment.json',
                                       'candidateCloudDistanceKm': 5.,
                                       'basis': 'R7, Landsat 7 cloud-proximity validation; applicability to Al Reem/Landsat 9 proposed only'},
            'limitations': ['No new numerical weather tolerance is recommended by these data-driven diagnostics.',
                            'Five dates do not support robust climatological inference or causal claims.',
                            'Half-support references test spatial sensitivity, not nonurban matching.',
                            'Bootstrap intervals in the original A02 cover sampled-date resampling only.']}


def write_equal(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()
    if path.exists() and path.read_bytes() != raw:
        raise ValueError('Assessment differs; select a new versioned output directory')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open('xb') as stream:
            stream.write(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--capture-inputs', action='store_true', help='Read existing local catalogue/S3 grids; no provider ingestion')
    args = parser.parse_args()
    if args.capture_inputs:
        capture_inputs()
        print('Verified existing local native-source index and five retained grids; no provider ingestion')
        return
    result, observations = assess(json.loads(POLICY.read_text()))
    write_equal(args.output / 'acquisition-assessment.json', result)
    write_equal(args.output / 'sensitivity-analysis.json', sensitivity(result, observations))
    print(json.dumps({'acquisitions': len(result['acquisitions']), 'pairs': len(result['pairs']),
                      'counts': result['counts'], 'policySha256': result['policySha256'],
                      'scientificAcceptanceAllowed': False, 'reviewStatus': 'PENDING_REVIEW'}))


if __name__ == '__main__':
    main()
