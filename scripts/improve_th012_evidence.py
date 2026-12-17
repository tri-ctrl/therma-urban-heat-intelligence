"""Targeted metadata discovery and offline evidence audit; no scientific approval.

Only --discover performs anonymous catalogue GETs. It never downloads image assets,
uses signed URLs or writes production data. Offline reports reuse immutable inputs.
Run in the existing worker test image for metric geometry and A02 dependencies.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'packages/science'))
sys.path.insert(0, str(ROOT / 'scripts'))
from comparability_evidence import NoRedirect, utc, verified_bytes
from assess_th012_science import load_evidence, write_equal

RAW = ROOT / '.artifacts/TH-012-S-targeted'
OLD = ROOT / '.artifacts/TH-012/scientific-blocker'
OUT = ROOT / 'docs/validation/TH-012-S/targeted-v1'
CATALOGUES = {
    'LANDSAT': ('https://planetarycomputer.microsoft.com/api/stac/v1', 'landsat-c2-l2'),
    'SENTINEL2': ('https://earth-search.aws.element84.com/v1', 'sentinel-2-l2a'),
}
REQUIRED = {'LANDSAT': ['lwir11', 'qa_pixel', 'qa_radsat', 'qa', 'cdist'],
            'SENTINEL2': ['red', 'nir', 'scl']}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def geometry():
    from shapely.geometry import shape
    return shape(json.loads((ROOT / 'docs/study-areas/al-reem-proposal-v1/proposal.geojson').read_text())['geometry'])


def fetch(name, url):
    """Immutable bounded provider receipts; redirects/authentication are prohibited."""
    parsed = urlsplit(url)
    hosts = {urlsplit(v[0]).hostname for v in CATALOGUES.values()}
    if parsed.scheme != 'https' or parsed.hostname not in hosts or parsed.port not in (None, 443) or parsed.username or parsed.password or parsed.fragment:
        raise ValueError('Unapproved catalogue URL')
    if any(k in parsed.query.lower() for k in ('token=', 'sig=', 'secret=')):
        raise ValueError('Credentials are not catalogue evidence')
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / (name + '.receipt.json')
    if path.exists():
        receipt = json.loads(path.read_text())
        if receipt['url'] != url:
            raise ValueError('Changed query requires a new evidence version')
        return json.loads(verified_bytes(RAW / (name + '.json'), receipt['sha256'], receipt['byteSize'])), receipt
    receipt = {'url': url, 'method': 'GET', 'retrievedAt': datetime.now(timezone.utc).isoformat()}
    with build_opener(NoRedirect()).open(Request(url, headers={'User-Agent': 'THERMA-targeted-evidence/1.0'}), timeout=30) as response:
        raw = response.read(24 * 1024 * 1024 + 1)
        if len(raw) > 24 * 1024 * 1024:
            raise ValueError('Catalogue response exceeds bound')
        data = json.loads(raw)
        receipt.update(httpStatus=response.status, sha256=sha(raw), byteSize=len(raw), contentType=response.headers.get('Content-Type'))
    (RAW / (name + '.json')).write_bytes(raw)
    write_equal(path, receipt)
    return data, receipt


def discover():
    geom = json.loads((ROOT / 'docs/study-areas/al-reem-proposal-v1/proposal.geojson').read_text())['geometry']
    def positions(value):
        if len(value) >= 2 and isinstance(value[0], (int, float)):
            yield value
        else:
            for child in value:
                yield from positions(child)
    points = list(positions(geom['coordinates']))
    bbox = ','.join(map(str, (min(p[0] for p in points), min(p[1] for p in points),
                             max(p[0] for p in points), max(p[1] for p in points))))
    # Separate approved summers avoid expanding season scope or arbitrary cloud filters.
    for provider, (base, collection) in CATALOGUES.items():
        for year in range(2023, 2027):
            url = base + '/search?' + urlencode({'collections': collection, 'bbox': bbox,
                'datetime': f'{year}-06-01T00:00:00Z/{year}-09-30T23:59:59Z', 'limit': 100})
            for page in range(12):
                data, receipt = fetch(f'{provider.lower()}-{year}-{page}', url)
                if not isinstance(data.get('features'), list) or len(data['features']) > 1000:
                    raise ValueError('Invalid/bounded STAC page required')
                print(provider, year, page, len(data['features']), receipt['httpStatus'], flush=True)
                links = [l for l in data.get('links', []) if l.get('rel') == 'next']
                if not links:
                    break
                if len(links) != 1 or links[0].get('method', 'GET') != 'GET' or urlsplit(links[0]['href']).hostname != urlsplit(base).hostname:
                    raise ValueError('Unsafe or unsupported pagination')
                url = links[0]['href']
            else:
                raise ValueError('Catalogue incomplete at page bound')


def inventory():
    from shapely.geometry import shape
    from shapely.ops import transform
    from pyproj import Transformer
    aoi = geometry()
    project = Transformer.from_crs(4326, 32640, always_xy=True).transform
    metric_aoi = transform(project, aoi)
    old = json.loads((ROOT / 'docs/validation/TH-012-S/acquisition-assessment.json').read_text())
    retained = {s['sceneId']: s for s in old['acquisitions']}
    items, queries = {}, []
    for provider, (_, collection) in CATALOGUES.items():
        for year in range(2023, 2027):
            complete = False
            for page in range(12):
                name = f'{provider.lower()}-{year}-{page}'
                receipt = json.loads((RAW / (name + '.receipt.json')).read_text())
                data = json.loads(verified_bytes(RAW / (name + '.json'), receipt['sha256'], receipt['byteSize']))
                queries.append({**receipt, 'provider': provider, 'year': year, 'page': page})
                for item in data['features']:
                    props, assets = item['properties'], item['assets']
                    stamp = utc(props['datetime'])
                    if stamp.year != year or stamp.month not in (6, 7, 8, 9) or item['collection'] != collection:
                        raise ValueError('Catalogue response outside approved temporal scope')
                    footprint = shape(item['geometry'])
                    if not footprint.intersects(aoi):
                        continue
                    coverage = transform(project, footprint).intersection(metric_aoi).area / metric_aoi.area
                    missing = [key for key in REQUIRED[provider] if key not in assets]
                    if provider == 'LANDSAT':
                        missing += [] if any(k in assets for k in ('mtl.json', 'mtl.xml')) else ['native MTL']
                    same = props.get('platform') == 'landsat-9'
                    compatible = provider == 'LANDSAT' and props.get('platform') in ('landsat-8', 'landsat-9') and props.get('landsat:correction') == 'L2SP' and not missing
                    previous = retained.get(item['id'])
                    native_receipt_path = RAW / (item['id'] + '.mtl.receipt.json')
                    native_receipt, native_stamp = None, None
                    if native_receipt_path.exists():
                        native_receipt = json.loads(native_receipt_path.read_text())
                        native_raw = verified_bytes(RAW / (item['id'] + '.mtl.xml'), native_receipt['sha256'], native_receipt['byteSize'])
                        if b'<!DOCTYPE' in native_raw.upper() or b'<!ENTITY' in native_raw.upper():
                            raise ValueError('Unsafe native metadata')
                        mtl = ET.fromstring(native_raw)
                        image = mtl.find('IMAGE_ATTRIBUTES')
                        identity = mtl.find('PRODUCT_CONTENTS/LANDSAT_PRODUCT_ID').text
                        native_stamp = image.find('DATE_ACQUIRED').text + 'T' + image.find('SCENE_CENTER_TIME').text
                        if not identity.startswith(item['id'].rsplit('_02_', 1)[0] + '_') or utc(native_stamp) != stamp:
                            raise ValueError('Native candidate identity/timestamp mismatch')
                    row = {'id': item['id'], 'provider': provider, 'collection': collection,
                        'catalogueAcquiredAtUtc': props['datetime'],
                        'nativeAcquiredAtUtc': previous['nativeAcquiredAt'] if previous else native_stamp,
                        'nativeTimestampNullReason': None if previous or native_stamp else 'NATIVE_MTL_NOT_RETRIEVED; STAC_TIMESTAMP_PRESERVED',
                        'nativeMetadataReceipt': native_receipt,
                        'sensor': props.get('platform'), 'instruments': props.get('instruments'),
                        'productVersion': {k: props[k] for k in props if k.startswith(('landsat:collection', 'landsat:correction', 's2:processing', 's2:product', 'processing:'))},
                        'sceneCloudPercent': props.get('eo:cloud_cover'),
                        'qualityMetadata': {k: props[k] for k in props if any(t in k for t in ('cloud', 'nodata', 'saturated', 'degraded', 'quality', 'sun_', 'wrs_'))},
                        'geometricAoiFootprintFraction': min(1., coverage),
                        'validAoiCoverageFraction': previous['gridEvidence']['validAreaFraction'] if previous else None,
                        'validAoiCoverageNullReason': None if previous else 'NATIVE_QA_NOT_PROCESSED; FOOTPRINT_IS_NOT_VALID_COVERAGE',
                        'dataAvailability': 'ASSETS_ADVERTISED; BYTE_ACCESS_UNVERIFIED' if not previous else 'RETAINED_ORIGINALS_VERIFIED',
                        'advertisedAssets': sorted(assets), 'missingRequiredAssets': missing,
                        'processingCompatibility': ('EXISTING_A01_CANDIDATE; SCIENTIFIC_REVIEW_REQUIRED' if same and compatible else
                            'A01_SUPPORTS_LANDSAT8; MIXED_SENSOR_POLICY_REVIEW_REQUIRED' if compatible else
                            'OPTICAL_REFERENCE_CANDIDATE; NOT_THERMAL' if provider == 'SENTINEL2' and not missing else 'NOT_COMPATIBLE_WITH_EXISTING_INPUT_REQUIREMENTS'),
                        'retainedLSTRunId': previous['lstRunId'] if previous else None,
                        'catalogueItemUrl': next((l['href'] for l in item.get('links', []) if l.get('rel') == 'self'), None),
                        'itemCanonicalSha256': sha(json.dumps(item, sort_keys=True, separators=(',', ':')).encode()),
                        'pageSha256': receipt['sha256'], 'receiptFile': str((RAW / (name + '.receipt.json')).relative_to(ROOT)),
                        'priorityBasis': 'Evidence completeness, same sensor, footprint, cloud metadata, chronological identity; no LST/hotspot yield',
                        'processingDecision': 'REUSE_RETAINED' if previous else 'DISCOVERY_ONLY; NO_IMAGE_DOWNLOAD_OR_PROCESSING'}
                    key = (provider, item['id'])
                    if key in items and items[key]['itemCanonicalSha256'] != row['itemCanonicalSha256']:
                        raise ValueError('Conflicting duplicate catalogue item')
                    items[key] = row
                complete = not any(l.get('rel') == 'next' for l in data.get('links', []))
                if complete:
                    break
            if not complete:
                raise ValueError('Incomplete inventory')
    rows = sorted(items.values(), key=lambda r: (r['provider'], r['catalogueAcquiredAtUtc'], r['id']))
    # Ranking is metadata triage, not acquisition eligibility or scientific selection.
    candidates = [r for r in rows if r['provider'] == 'LANDSAT' and r['retainedLSTRunId'] is None and 'NOT_COMPATIBLE' not in r['processingCompatibility']]
    candidates.sort(key=lambda r: (bool(r['missingRequiredAssets']), r['sensor'] != 'landsat-9',
                                   r['catalogueAcquiredAtUtc'][:4] != '2023',
                                   str(r['qualityMetadata'].get('landsat:wrs_path', '')).lstrip('0') != '160',
                                   r['nativeMetadataReceipt'] is None,
                                   -round(r['geometricAoiFootprintFraction'], 10),
                                   r['sceneCloudPercent'] if r['sceneCloudPercent'] is not None else math.inf,
                                   r['catalogueAcquiredAtUtc'], r['id']))
    return {'algorithm': 'TH012_TARGETED_INVENTORY/1.0.0', 'status': 'DISCOVERY_ONLY',
        'scope': old['scope'], 'queries': queries, 'paginationComplete': True,
        'counts': dict(Counter(f"{r['provider']}/{r['sensor']}/{r['catalogueAcquiredAtUtc'][:4]}" for r in rows)),
        'priorityOrder': [r['id'] for r in candidates], 'items': rows,
        'scientificAcceptanceAllowed': False,
        'limitations': ['Footprint overlap is geometric coverage, not QA-valid area.',
                       'New acquisition timestamps are STAC values; native MTL precision is unknown until retrieval.',
                       'Mixed sensors/years require separately justified comparability and reference stability decisions.',
                       'No cloud metadata cutoff, satellite asset probe, new weather source or approved candidate subset is inferred.']}


def candidate_metadata():
    """Four bounded native XML examples; never downloads image/QA rasters."""
    receipt = json.loads((RAW / 'landsat-2023-0.receipt.json').read_text())
    page = json.loads(verified_bytes(RAW / 'landsat-2023-0.json', receipt['sha256'], receipt['byteSize']))
    retained = {s['sceneId'] for s in json.loads((ROOT / 'docs/validation/TH-012-S/acquisition-assessment.json').read_text())['acquisitions']}
    eligible = [i for i in page['features'] if i['properties'].get('platform') in ('landsat-8','landsat-9')
                and i['properties'].get('landsat:wrs_path') == '160' and i['properties'].get('landsat:correction') == 'L2SP']
    selected = [i for i in eligible if i['properties']['platform'] == 'landsat-9' and i['id'] not in retained]
    selected += sorted([i for i in eligible if i['properties']['platform'] == 'landsat-8'],
                       key=lambda i:(i['properties']['eo:cloud_cover'],i['properties']['datetime']))[:1]
    if len(selected) != 4:
        raise ValueError('Changed candidate set requires a new evidence version')
    for item in selected:
        path = RAW / (item['id'] + '.mtl.xml')
        receipt_path = RAW / (item['id'] + '.mtl.receipt.json')
        if receipt_path.exists():
            stored = json.loads(receipt_path.read_text())
            verified_bytes(path, stored['sha256'], stored['byteSize'])
            print(item['id'], 'retained native XML verified')
            continue
        href = item['assets']['mtl.xml']['href']
        if urlsplit(href).hostname != 'landsateuwest.blob.core.windows.net' or not href.endswith('_MTL.xml'):
            raise ValueError('Unapproved native metadata source')
        try:
            opener = build_opener(NoRedirect())
            with opener.open('https://planetarycomputer.microsoft.com/api/sas/v1/sign?' + urlencode({'href':href}), timeout=30) as response:
                signed = json.loads(response.read(65537))['href']
            if urlsplit(signed).hostname != urlsplit(href).hostname or not signed.startswith(href + '?'):
                raise ValueError('Signer changed source')
            with opener.open(signed, timeout=30) as response:
                raw = response.read(1024 * 1024 + 1)
        except Exception:
            raise ValueError('Native metadata retrieval failed; signed URL details redacted') from None
        if len(raw)>1024*1024 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper() or ET.fromstring(raw).tag!='LANDSAT_METADATA_FILE':
            raise ValueError('Invalid native XML')
        path.write_bytes(raw)
        write_equal(receipt_path, {'itemId':item['id'], 'sourceUrl':href,
            'access':'ANONYMOUS_PROVIDER_SIGNER; signed URL not persisted',
            'retrievedAt':datetime.now(timezone.utc).isoformat(), 'httpStatus':200,
            'sha256':sha(raw), 'byteSize':len(raw),
            'selectionBasis':'all three remaining 2023 Landsat9 path160 scenes plus lowest-cloud chronological Landsat8 path160 metadata example; no thermal-result selection'})
        print(item['id'], 'new native XML verified')


def haversine(lat, lon, lat2, lon2):
    a, b = map(math.radians, (lat, lat2))
    h = math.sin((b-a)/2)**2 + math.cos(a)*math.cos(b)*math.sin(math.radians(lon2-lon)/2)**2
    return 6371008.8 * 2 * math.asin(math.sqrt(h))


def weather():
    """Extract raw history/precipitation without choosing a wetness policy/window."""
    report, profiles, _, counts = load_evidence()
    receipt = json.loads((OLD / 'isd-history.retrieval.json').read_text())
    history = list(csv.DictReader(io.StringIO(verified_bytes(OLD / 'isd-history.raw', receipt['sha256'], receipt['byteSize']).decode())))
    point = json.loads((OLD / 'retained-source-snapshot.json').read_text())['requestPoint']
    stations = []
    for station in ('412160', '412170'):
        meta = next(r for r in history if r['USAF'] == station and r['WBAN'] == '99999')
        name = 'noaa-isd-' + station
        source = json.loads((OLD / (name + '.retrieval.json')).read_text())
        compressed = verified_bytes(OLD / (name + '.raw'), source['sha256'], source['byteSize'])
        coords, types, days, precipitation = Counter(), Counter(), {}, []
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
            total = 0
            for raw in stream:
                total += len(raw)
                if total > 32 * 1024 * 1024 or len(raw) > 20000:
                    raise ValueError('Annual ISD decode exceeds bound')
                line = raw.decode('ascii').rstrip('\r\n')
                if line[4:15] != station + '99999':
                    raise ValueError('Annual station identity mismatch')
                stamp = datetime.strptime(line[15:27], '%Y%m%d%H%M').replace(tzinfo=timezone.utc).isoformat()
                if not stamp.startswith('2023-'):
                    raise ValueError('Unexpected annual data year')
                coords[(line[28:34], line[34:41], line[46:51])] += 1
                types[line[41:46]] += 1
                day = days.setdefault(stamp[:10], {'reports': 0, 'precipitationFieldCount': 0, 'nonmissingPrecipitationFieldCount': 0})
                day['reports'] += 1
                # AA is a fixed ISD liquid-precipitation group, only within ADD,
                # before REM/EQD. REM text is never decoded as observations.
                additional = line[108:] if line[105:108] == 'ADD' else ''
                additional = re.split(r'REM|EQD', additional, maxsplit=1)[0]
                for match in re.finditer(r'AA([1-4])(\d{2})(\d{4})([0-9A-Z])([0-9A-Z])', additional):
                    group, period, depth, condition, qc = match.groups()
                    missing = depth == '9999' or period == '99'
                    row = {'observedAtUtc': stamp, 'group': 'AA' + group, 'reportType': line[41:46],
                           'sourceRecordSha256': sha(raw),
                           'periodHours': None if period == '99' else int(period),
                           'depthMm': None if depth == '9999' else int(depth)/10,
                           'conditionCode': condition, 'providerQualityCode': qc,
                           'nullReason': 'PROVIDER_SENTINEL' if missing else None}
                    precipitation.append(row)
                    day['precipitationFieldCount'] += 1
                    day['nonmissingPrecipitationFieldCount'] += not missing
        station_days = []
        for p in profiles:
            path = OLD / f"isd-{station}99999-{p['nativeAcquiredAt'][:10]}.raw"
            rec = json.loads((path.with_suffix('.retrieval.json')).read_text())
            records = json.loads(verified_bytes(path, rec['sha256'], rec['byteSize']))
            station_days.append({'date': p['nativeAcquiredAt'][:10], 'sourceSha256': rec['sha256'],
                'reportedPositions': [list(v) for v in sorted({(r.get('LATITUDE'), r.get('LONGITUDE'), r.get('ELEVATION')) for r in records})],
                'precipitationFields': [{'observedAtUtc': r['DATE'] + 'Z', **{k:v for k,v in r.items() if re.fullmatch(r'AA[1-4]', k)}} for r in records if any(re.fullmatch(r'AA[1-4]', k) for k in r)]})
        stations.append({'stationId': station + '99999', 'history': meta, 'historyReceipt': receipt,
            'centroidDistanceMeters': haversine(float(meta['LAT']), float(meta['LON']), point['coordinates'][1], point['coordinates'][0]),
            'sensorHeightsMeters': None, 'sensorHeightsNullReason': 'NOT_IN_RETAINED_STATION_HISTORY_OR_ISD_REPORTS',
            'sitingCalibrationExposure': None, 'sitingNullReason': 'STATION_LOGBOOK_OR_AUTHORIZED_OPERATOR_METADATA_REQUIRED',
            'annualReceipt': source, 'annualPositionAndElevationCounts': [{'rawLatitude':k[0], 'rawLongitude':k[1], 'rawElevationMeters':k[2], 'reports':v} for k,v in sorted(coords.items())],
            'annualReportTypes': dict(types), 'dailyAvailability': days, 'annualPrecipitationFields': precipitation,
            'acquisitionDayEvidence': station_days, 'representativeness': 'NOT_ESTABLISHED',
            'antecedentDecision': 'NOT_ESTABLISHED; NO_WINDOW_OR_QC_POLICY_SELECTED',
            'limitations': ['Archive/source coordinates must be reconciled; elevation is not instrument height.',
                'Airport distance and coordinates do not establish coastal urban representativeness.',
                'AA accumulation intervals overlap; do not sum records or duplicate report types.',
                'Condition/quality codes and trace/missing intervals need review; absent AA does not mean zero rainfall.',
                'Airport precipitation cannot establish local irrigation, urban surface moisture or soil wetness.']})
    power = []
    for p in profiles:
        day = p['nativeAcquiredAt'][:10]
        name = 'power-' + day
        rec = json.loads((OLD / (name + '.retrieval.json')).read_text())
        data = json.loads(verified_bytes(OLD / (name + '.raw'), rec['sha256'], rec['byteSize']))
        rain = data['properties']['parameter']['PRECTOTCORR']
        fill = data['header']['fill_value']
        power.append({'date': day, 'sourceSha256': rec['sha256'], 'unit': data['parameters']['PRECTOTCORR']['units'],
            'hourLabels': rain, 'nonmissingHours': sum(v != fill for v in rain.values()),
            'preOverpassHourLabels': [k for k in rain if k < day.replace('-', '') + '06'],
            'antecedentEvidence': 'ACQUISITION_DAY_ONLY; PREVIOUS_DAYS_ABSENT', 'evidenceClass': 'MODELLED'})
    return {'algorithm': 'TH012_TARGETED_WEATHER/1.0.0', 'retainedCounts': counts,
        'stations': stations, 'powerPrecipitation': power,
        'temporalAlignment': [{'sceneId':p['sceneId'], 'nativeAcquiredAt':p['nativeAcquiredAt'],
            'stations':[{'stationId':s['stationId'], 'actualOffsetsSeconds':s['actualOffsetsSeconds'], 'variables':s['variables']} for s in p['stations']]} for p in profiles],
        'formatSpecification': {'url': 'https://www.ncei.noaa.gov/pub/data/noaa/isd-format-document.pdf',
            'sha256': sha((RAW / 'isd-format-verified.pdf').read_bytes()), 'pages': '13-14, AA1-AA4'},
        'scientificAcceptanceAllowed': False, 'additionalObservationRetrieval': 'NONE; RETAINED_ANNUAL_ARCHIVES_REUSED'}


def references(inv):
    """Available contemporary optical evidence is distinct from accepted members."""
    profiles = json.loads((ROOT / 'docs/validation/TH-012-S/acquisition-assessment.json').read_text())['acquisitions']
    optical = [r for r in inv['items'] if r['provider'] == 'SENTINEL2' and r['catalogueAcquiredAtUtc'].startswith('2023')]
    nearest = []
    for scene in profiles:
        ordered = sorted(optical, key=lambda r: (abs((utc(r['catalogueAcquiredAtUtc'])-utc(scene['nativeAcquiredAt'])).total_seconds()), r['id']))
        # Report all tied nearest dates/tiles, without asserting a matching tolerance.
        nearest_date = ordered[0]['catalogueAcquiredAtUtc'][:10]
        nearest.append({'sceneId': scene['sceneId'], 'nativeAcquiredAt': scene['nativeAcquiredAt'],
            'candidates': [{'id':r['id'], 'acquiredAt':r['catalogueAcquiredAtUtc'],
                'offsetSeconds':(utc(r['catalogueAcquiredAtUtc'])-utc(scene['nativeAcquiredAt'])).total_seconds(),
                'sceneCloudPercent':r['sceneCloudPercent'], 'qualityMetadata':r['qualityMetadata'],
                'nativeQaCoverage':None, 'nativeQaNullReason':'OPTICAL_QA_NOT_PROCESSED', 'pageSha256':r['pageSha256']}
                for r in ordered if r['catalogueAcquiredAtUtc'][:10] == nearest_date]})
    return {'algorithm':'TH012_REFERENCE_AVAILABILITY/1.0.0', 'status':'EXPLORATORY_EVIDENCE_AUDIT',
        'nearestOpticalMetadata':nearest, 'approvedReferenceMembers':None,
        'membersNullReason':'NO_REVIEWED_CONTEMPORARY_CLASSIFICATION_STABILITY_AND_MATCHING_PROTOCOL',
        'categories':[
            {'category':'FIXED_URBAN_RELATIVE', 'surfaceClassification':'Mixed urban land; not a nonurban class',
             'existingEvidence':'708 fixed full accepted cells; five native thermal dates',
             'temporalSuitability':'Thermal support aligned; physical surface stability unestablished',
             'observationQuality':'Original QA retained; stricter cloud mask excludes June dates',
             'missing':'Contemporary class/change/irrigation assessment; covariance and surface-change review'},
            {'category':'VEGETATED', 'surfaceClassification':'Sentinel SCL class 4 candidate; NDVI cannot establish canopy or nonurban character',
             'existingEvidence':'One retained 2023-09-30 optical date plus catalogue candidates',
             'temporalSuitability':'Same-day candidates June20/Sep08; other dates offset; tolerance unapproved',
             'observationQuality':'SCL/cloud/shadow/native valid fractions require actual evaluation',
             'missing':'Multi-date stable members; irrigation, soil wetness and urban-park versus nonurban distinction'},
            {'category':'NON_VEGETATED', 'surfaceClassification':'SCL class 5 cannot separate bare desert, construction and impervious surfaces',
             'existingEvidence':'Authoritative SCL semantics and contemporary optical catalogue; no current member classification',
             'temporalSuitability':'Multi-date classification needed; construction/reclamation risk',
             'observationQuality':'Classification error and thermal mixed footprints unresolved',
             'missing':'Verified bare versus built class and temporal stability; coastal/elevation covariates'},
            {'category':'BUILT_OR_IMPERVIOUS', 'surfaceClassification':'No verified contemporary inventory; SCL5 or NDBI alone is insufficient',
             'existingEvidence':'2026 OSM and historical 2021 WorldCover context only',
             'temporalSuitability':'Cannot assign 2023 surface class from 2026 mapped objects',
             'observationQuality':'OSM completeness unknown; no suitable canopy data',
             'missing':'Contemporary reviewed land-cover evidence distinguishing construction/bare surfaces'},
            {'category':'WATER_OR_COASTAL_MIXED', 'surfaceClassification':'SCL6 candidate water; inherited A01 excludes water',
             'existingEvidence':'Approved coastline geometry and native water QA',
             'temporalSuitability':'Coastline source vintages differ; tide/mixed-footprint history absent',
             'observationQuality':'Water differs in thermal inertia/emissivity and is not a land reference substitute',
             'missing':'Any scientific case for an alternative water estimand; no such method authorized'},
            {'category':'GENUINE_MATCHED_NONURBAN', 'surfaceClassification':'No contemporary matched inventory',
             'existingEvidence':'Historical WorldCover is context, not contemporary matching evidence',
             'temporalSuitability':'Surface stability and weather alignment required for actual dates',
             'observationQuality':'Elevation, coast/exposure and land-cover balance unestablished',
             'missing':'Reviewer-defined estimand/covariates/member rules plus separate approval; external AOI needs owner authorization'}],
        'referenceSelection':'No selection using temperature outcomes or original 13 hotspot cells',
        'additionalRasterProcessing':'NONE; review class distinction and temporal/stability requirements before collecting imagery',
        'scientificAcceptanceAllowed':False}


def antecedent_support():
    """Expose all retained within-day pre-overpass reports; no chosen antecedent window."""
    original = json.loads((ROOT / 'docs/validation/TH-012-comparability-evidence.json').read_text())
    checksum = original['normalizedEvidenceSha256']
    normalized = json.loads(verified_bytes(OLD / 'normalized' / (checksum + '.json'), checksum))
    scenes = []
    for acquisition in original['acquisitions']:
        native = acquisition['nativeAcquiredAt']
        stations = []
        for source in normalized:
            data = source['normalized']
            if 'stationId' not in data or not data['records'][0]['observedAtUtc'].startswith(native[:10]):
                continue
            records = [{**r, 'offsetSeconds':(utc(r['observedAtUtc'])-utc(native)).total_seconds()}
                       for r in data['records'] if utc(r['observedAtUtc']) < utc(native)]
            stations.append({'stationId':data['stationId'], 'sourceSha256':source['sourceSha256'],
                'reports':records, 'availableSupport':'ACTUAL_ACQUISITION_UTC_DAY_REPORTS_BEFORE_NATIVE_OVERPASS_ONLY',
                'scientificallyRequiredAntecedentWindow':None,
                'windowNullReason':'NO_REVIEWED_ANTECEDENT_VARIABLE_OR_WINDOW',
                'previousDays':'ANNUAL_ARCHIVES_AVAILABLE; NO_MULTI_DAY_WEATHER_METHOD_SELECTED'})
        scenes.append({'sceneId':acquisition['sceneId'], 'nativeAcquiredAt':native, 'stations':stations})
    return {'algorithm':'TH012_RETAINED_ANTECEDENT_SUPPORT/1.0.0', 'normalizedEvidenceSha256':checksum,
        'evidenceClass':'OBSERVED', 'acquisitions':scenes, 'scientificAcceptanceAllowed':False,
        'limitations':['Retained reports retain QC, duplicates, variable-wind flags, source support and null reasons.',
            'Within-day available support is not an approved antecedent duration or an interpolated overpass estimate.',
            'No breeze phase, rainfall absence, irrigation, surface/soil moisture or meteorological equivalence inferred.']}


def agreement(a, b, cell_ids):
    """Compare supported classifications; null support is never non-hot membership."""
    hot_a, hot_b = ({c for group in x['components'] for c in group} for x in (a, b))
    supported = [c for c, x, y in zip(cell_ids, a['persistenceByCell'], b['persistenceByCell']) if x is not None and y is not None]
    common = set(supported)
    union = (hot_a | hot_b) & common
    return {'commonSupportedCells': len(common), 'unsupportedCells': [c for c in cell_ids if c not in common],
        'hotspotMembersAdded': sorted((hot_b-hot_a) & common), 'hotspotMembersRemoved': sorted((hot_a-hot_b) & common),
        'membershipJaccard': len(hot_a & hot_b & common)/len(union) if union else None,
        'jaccardNullReason': None if union else 'NO_COMMON_SUPPORTED_HOTSPOT_UNION',
        'classificationAgreementFraction': sum((c in hot_a) == (c in hot_b) for c in supported)/len(supported) if supported else None,
        'agreementNullReason': None if supported else 'NO_COMMON_SUPPORTED_PERSISTENCE',
        'componentOverlap': [{'fromComponent':i, 'toComponent':j, 'intersectionCells':len(set(x)&set(y)&common),
            'unionCells':len((set(x)|set(y))&common)} for i,x in enumerate(a['components']) for j,y in enumerate(b['components'])],
        'identicalComponentMemberships': sum(set(x) == set(y) for x in a['components'] for y in b['components'])}


def robustness():
    source = ROOT / 'docs/validation/TH-012-S/sensitivity-analysis.json'
    raw = source.read_bytes()
    sensitivity = json.loads(raw)
    cases = sensitivity['baselineAndReferenceCases']
    ids = sensitivity['cellIds']
    native = ROOT / 'docs/validation/TH-012-S/native-qa-assessment.json'
    return {'algorithm': 'TH012_CLASSIFICATION_AGREEMENT/1.0.0', 'status': 'UNPUBLISHED_RESEARCH_CANDIDATES',
        'sourceSensitivitySha256': sha(raw), 'sourceNativeQaSha256': sha(native.read_bytes()),
        'cellIds': ids, 'cases': [{'id': c['id'], 'components': c['components'], 'minimumObservationRequirement': c['minimumObservationRequirement'],
            'classificationByCell': [None if v is None else cell in {x for g in c['components'] for x in g} for cell,v in zip(ids,c['persistenceByCell'])]} for c in cases],
        'pairwiseAgreement': [{'from':a['id'], 'to':b['id'], **agreement(a,b,ids)} for a,b in itertools.combinations(cases,2)],
        'missingData': {'originalBoundaryCells':sum(v is None for v in cases[0]['persistenceByCell']),
            'leaveOneAcquisitionOut': 'ALL_PERSISTENCE_UNAVAILABLE; NOT_EVIDENCE_OF_NO_HOTSPOTS',
            'stricterNativeQa': 'FEWER_THAN_FIVE_ELIGIBLE_DATES; NO_SUPPORTED_CLASSIFICATION',
            'imputation': 'NONE; NO_NEW_THRESHOLD_OR_MISSINGNESS_MODEL'},
        'contemporaryCategorySensitivity': None,
        'categorySensitivityNullReason': 'NO_APPROVED_CONTEMPORARY_STABLE_REFERENCE_MEMBER_INVENTORY',
        'scientificAcceptanceAllowed': False, 'statisticalConfidence': None,
        'limitations': ['Agreement is methodology agreement, not probability, statistical confidence or validation.',
            'All original method parameters and five-date requirement retained.',
            'Directional reference halves are spatial stress tests, not surface-class controls.',
            'An undefined/undersampled configuration is not a zero-hotspot comparison.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--discover', action='store_true')
    parser.add_argument('--candidate-metadata', action='store_true')
    args = parser.parse_args()
    if args.discover:
        discover()
        return
    if args.candidate_metadata:
        candidate_metadata()
        return
    OUT.mkdir(parents=True, exist_ok=True)
    inv = inventory()
    for name, fn in [('acquisition-inventory', lambda:inv), ('meteorological-completeness', weather),
                     ('reference-evidence', lambda:references(inv)), ('classification-agreement', robustness),
                     ('antecedent-weather-support', antecedent_support)]:
        value = fn()
        write_equal(OUT / (name + '.json'), value)
        print(name, sha((OUT / (name + '.json')).read_bytes()))


if __name__ == '__main__':
    main()
