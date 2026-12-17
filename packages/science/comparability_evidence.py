"""Versioned, read-only scientific evidence audit; never grants scientific approval.

Provider bytes remain in a local checksum-verified evidence bundle. This module
does not mutate published results, expand an AOI, interpolate weather or run A02.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

VERSION = '1.0.0'
LIMIT = 24 * 1024 * 1024
HOSTS = {'power.larc.nasa.gov', 'www.ncei.noaa.gov',
         'cds.climate.copernicus.eu', 'www.ncm.gov.ae'}
POWER_UNITS = {'T2M': 'C', 'T2MDEW': 'C', 'RH2M': '%', 'WS10M': 'm/s',
               'WD10M': 'Degrees', 'ALLSKY_SFC_SW_DWN': 'Wh/m^2', 'PRECTOTCORR': 'mm/hour'}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def utc(value):
    # datetime has microsecond resolution; never replace the retained native string.
    value = re.sub(r'(\.\d{6})\d+(?=Z|[+-]\d{2}:\d{2}$)', r'\1', value)
    stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if stamp.tzinfo is None:
        raise ValueError('Explicit timestamp timezone required')
    return stamp.astimezone(timezone.utc)


def verified_bytes(path, checksum, size=None):
    with Path(path).open('rb') as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT or (size is not None and len(raw) != size) or hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError('Evidence size or checksum mismatch')
    return raw


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def capture(directory, name, url):
    """Bounded anonymous official-provider GET, with immutable replay by default.

HTTP 200 is transport evidence only. Decoders separately reject HTML, invalid
schemas, missing values and changed units. HTTP failures are retained, not hidden.
    """
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.hostname not in HOSTS or parsed.port not in (None, 443)
            or parsed.username or parsed.password or parsed.fragment or not re.fullmatch('[a-z0-9-]+', name)):
        raise ValueError('Outside anonymous evidence connector allowlist')
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    record = root / (name + '.retrieval.json')
    if record.exists():
        metadata = json.loads(record.read_text())
        if metadata['url'] != url:
            raise ValueError('Cached request differs; use a new evidence directory')
        if metadata.get('sha256'):
            verified_bytes(root / (name + '.raw'), metadata['sha256'], metadata['byteSize'])
        return metadata
    metadata = {'url': url, 'method': 'GET', 'retrievedAt': datetime.now(timezone.utc).isoformat()}
    try:
        request = Request(url, headers={'User-Agent': 'THERMA-scientific-evidence/1.0'})
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError('Provider response exceeds evidence limit')
            metadata.update(httpStatus=response.status, byteSize=len(raw),
                            sha256=hashlib.sha256(raw).hexdigest(),
                            contentType=response.headers.get('Content-Type'),
                            lastModified=response.headers.get('Last-Modified'))
            with (root / (name + '.raw')).open('xb') as stream:
                stream.write(raw)
    except HTTPError as error:
        metadata['httpStatus'] = error.code
    except (OSError, ValueError) as error:
        metadata['errorType'] = type(error).__name__
    with record.open('x') as stream:
        stream.write(json.dumps(metadata, indent=2) + '\n')
    return metadata


def captured_json(directory, name):
    root = Path(directory)
    metadata = json.loads((root / (name + '.retrieval.json')).read_text())
    if metadata.get('httpStatus') != 200:
        raise ValueError('Provider did not return a complete response')
    raw = verified_bytes(root / (name + '.raw'), metadata['sha256'], metadata['byteSize'])
    # Content is checked even when a provider mislabels the HTTP Content-Type.
    return json.loads(raw), metadata


def native_acquisition(raw, asset, observation, stac):
    if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != asset['sha256']:
        raise ValueError('Original MTL checksum/size mismatch')
    if asset['assetName'] == 'mtl.xml':
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
            raise ValueError('XML declarations are prohibited')
        root = ET.fromstring(raw.decode('utf-8'))
        groups = root.findall('IMAGE_ATTRIBUTES')
        if root.tag != 'LANDSAT_METADATA_FILE' or len(groups) != 1:
            raise ValueError('Unambiguous native metadata required')
        group = groups[0]
        if len({c.tag for c in group}) != len(group):
            raise ValueError('Duplicate native metadata fields')
        image = {c.tag: c.text for c in group}
    elif asset['assetName'] == 'mtl.json':
        image = json.loads(raw)['LANDSAT_METADATA_FILE']['IMAGE_ATTRIBUTES']
    else:
        raise ValueError('Native MTL JSON/XML required')
    native = image['DATE_ACQUIRED'] + 'T' + image['SCENE_CENTER_TIME']
    if not re.fullmatch(r'\d{2}:\d{2}:\d{2}\.\d{7}Z', image['SCENE_CENTER_TIME']):
        raise ValueError('Expected original seven-digit UTC scene-center time')
    stamp = utc(native)
    local = stamp.astimezone(ZoneInfo('Asia/Dubai')).strftime('%Y-%m-%dT%H:%M:%S')
    local += '.' + image['SCENE_CENTER_TIME'].split('.')[1][:-1] + '+04:00'
    # Preserve the seven-digit USGS fraction. STAC truncates to microseconds;
    # equality here verifies that documented truncation, not full precision equality.
    if (utc(observation['acquiredAt']) != stamp or utc(stac['properties']['datetime']) != stamp
            or stac['id'] != asset['itemId'] or observation['sceneId'] != asset['itemId']
            or image['SPACECRAFT_ID'] != 'LANDSAT_9' or observation['sensor'] != 'landsat-9'
            or image['SENSOR_ID'] != 'OLI_TIRS' or int(image['WRS_PATH']) != 160 or int(image['WRS_ROW']) != 43
            or not 2023 <= stamp.year <= 2026 or stamp.month not in (6, 7, 8, 9)):
        raise ValueError('Native/STAC/published acquisition identity differs from approved group')
    return {'sceneId': asset['itemId'], 'lstRunId': observation['sourceRunId'],
            'acquisitionRunId': asset['runId'], 'mtlAssetId': asset['id'],
            'mtlSha256': asset['sha256'], 'mtlFormat': asset['assetName'],
            'nativeAcquiredAt': native, 'publishedAcquiredAt': observation['acquiredAt'],
            'acquiredAtDubaiNative': local,
            'timestampComparison': 'EQUAL_AFTER_NATIVE_FRACTION_TRUNCATION_TO_MICROSECONDS',
            'spacecraft': image['SPACECRAFT_ID'], 'sensor': image['SENSOR_ID'],
            'path': int(image['WRS_PATH']), 'row': int(image['WRS_ROW']),
            'solarElevationDegrees': float(image['SUN_ELEVATION']),
            'solarAzimuthDegrees': float(image['SUN_AZIMUTH']),
            'sceneCloudPercent': float(image['CLOUD_COVER']),
            'sceneLandCloudPercent': float(image['CLOUD_COVER_LAND']),
            'nativeThermalResolutionMeters': 100, 'deliveredPixelMeters': 30,
            'analysisGridMeters': 100, 'evidenceClass': 'OBSERVED', 'reviewStatus': 'PENDING'}


def power_url(day, longitude, latitude):
    return 'https://power.larc.nasa.gov/api/temporal/hourly/point?' + urlencode({
        'parameters': ','.join(POWER_UNITS), 'community': 'RE',
        'longitude': longitude, 'latitude': latitude, 'start': day.replace('-', ''),
        'end': day.replace('-', ''), 'format': 'JSON', 'time-standard': 'UTC'}, safe=',')


def station_url(day, station):
    if not re.fullmatch(r'\d{11}', station):
        raise ValueError('ISD station identity required')
    return 'https://www.ncei.noaa.gov/access/services/data/v1?' + urlencode({
        'dataset': 'global-hourly', 'stations': station, 'startDate': day,
        'endDate': day, 'format': 'json', 'includeAttributes': 'true'})


def power_series(document, day):
    header = document['header']
    if header['time_standard'] != 'UTC' or header['start'] != day.replace('-', '') or header['end'] != day.replace('-', ''):
        raise ValueError('POWER evidence requires exact requested day in UTC')
    series = document['properties']['parameter']
    expected = {day.replace('-', '') + f'{hour:02d}' for hour in range(24)}
    out = {}
    for variable, unit in POWER_UNITS.items():
        if document['parameters'][variable]['units'] != unit or set(series[variable]) != expected:
            raise ValueError('POWER units or hourly support changed')
        records = []
        for label, value in sorted(series[variable].items()):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError('Finite provider values required; preserve explicit fill sentinel')
            missing = value == header['fill_value']
            records.append({'timeLabelUtc': datetime.strptime(label, '%Y%m%d%H').replace(tzinfo=timezone.utc).isoformat(),
                            'value': None if missing else value,
                            'nullReason': 'PROVIDER_FILL_VALUE' if missing else None})
        out[variable] = {'unit': unit, 'evidenceClass': 'MODELLED',
                         'gridDegreesLatitudeLongitude': [1, 1] if variable == 'ALLSKY_SFC_SW_DWN' else [.5, .625],
                         'temporalSupport': 'PROVIDER_HOURLY_MEAN; exact averaging bounds not inferred',
                         'qaStatus': 'PROVIDER_QA_NOT_EXPOSED', 'records': records}
    return {'provider': 'NASA POWER', 'sources': header['sources'], 'api': header['api'],
            'returnedGeometry': document['geometry'], 'sourceGridCenter': None,
            'sourceGridCenterNullReason': 'NOT_RETURNED_BY_POINT_API', 'variables': out,
            'reviewStatus': 'PENDING', 'use': 'CANDIDATE_BACKGROUND_ONLY'}


def station_series(document, day, station):
    """Decode provider scaling/sentinels, retaining source QC and duplicate reports.

No station-height assumption, RH derivation, resampling or reviewer QA policy.
    """
    if not isinstance(document, list) or not document or len(document) > 500:
        raise ValueError('Bounded nonempty station-day observation array required')

    def measurement(encoded, missing, scale, unit, quality):
        value = float(encoded) / scale
        reason = 'PROVIDER_MISSING' if encoded == missing else 'PROVIDER_QC_SUSPECT_OR_ERRONEOUS' if quality in '2367' else None
        return {'value': None if reason else value, 'unit': unit, 'nullReason': reason,
                'providerEncodedValue': encoded, 'providerQualityCode': quality}

    records = []
    for row in document:
        # NCEI service DATE is UTC without a suffix per its ISD source format.
        label = row['DATE'] + 'Z'
        if row['STATION'] != station or utc(label).date().isoformat() != day:
            raise ValueError('Station or date differs from the requested evidence')
        temp, tq = row['TMP'].split(',')
        dew, dq = row['DEW'].split(',')
        direction, wq, wind_type, speed, sq = row['WND'].split(',')
        records.append({'observedAtUtc': label, 'reportType': row['REPORT_TYPE'],
                        'sourceCode': row['SOURCE'], 'providerQualityControl': row['QUALITY_CONTROL'],
                        'latitude': float(row['LATITUDE']), 'longitude': float(row['LONGITUDE']),
                        'stationElevationMeters': float(row['ELEVATION']),
                        'airTemperature': measurement(temp, '+9999', 10, 'degree_Celsius', tq),
                        'dewPoint': measurement(dew, '+9999', 10, 'degree_Celsius', dq),
                        'windSpeed': measurement(speed, '9999', 10, 'm/s', sq),
                        'windDirection': measurement(direction, '999', 1, 'degree_from_north', wq),
                        'windTypeCode': wind_type,
                        'precipitationFieldsRaw': {k: v for k, v in row.items() if re.fullmatch(r'AA\d', k)}})
    return {'provider': 'NOAA NCEI ISD', 'stationId': station, 'name': document[0]['NAME'],
            'evidenceClass': 'OBSERVED', 'spatialSupport': 'STATION_POINT; footprint representativeness unknown',
            'sensorHeightsMeters': None, 'sensorHeightsNullReason': 'NOT_PROVIDED_IN_SERVICE_RESPONSE',
            'radiation': None, 'radiationNullReason': 'NOT_INGESTED_FROM_THIS_PRODUCT',
            'records': sorted(records, key=lambda r: (r['observedAtUtc'], r['reportType'], r['sourceCode'])),
            'reviewStatus': 'PENDING', 'use': 'BACKGROUND_STATION_EVIDENCE_ONLY'}


def brackets(records, acquired_at, field):
    """Show adjacent reported time labels, preserving all duplicate source reports.

This is a review aid, without an approved temporal tolerance or interpolation.
    """
    stamp = utc(acquired_at)
    before = [utc(r[field]) for r in records if utc(r[field]) <= stamp]
    after = [utc(r[field]) for r in records if utc(r[field]) >= stamp]
    times = set(([max(before)] if before else []) + ([min(after)] if after else []))
    return [{**r, 'labelOffsetSeconds': (utc(r[field]) - stamp).total_seconds()}
            for r in records if utc(r[field]) in times]


def assessment(acquisitions, published_summary):
    """Report evidence completeness without inventing weather/reference policy."""
    dates = {utc(a['nativeAcquiredAt']).date() for a in acquisitions}
    return {'algorithm': {'id': 'COMPARABILITY_EVIDENCE_AUDIT', 'version': VERSION},
            'uniqueAcquisitions': len({a['sceneId'] for a in acquisitions}), 'uniqueDates': len(dates),
            'fiveDistinctDatesPresent': len(dates) >= 5,
            'scientificallyComparableScenes': None,
            'comparableScenesNullReason': 'NO_APPROVED_WEATHER_COMPARABILITY_POLICY_OR_REVIEW',
            'weatherComparability': 'NOT_ESTABLISHED', 'matchedReferenceStatus': 'NOT_APPROVED',
            'referenceEvidence': {'kind': published_summary['referenceKind'],
                                  'fixedFullCells': published_summary['referenceCells'],
                                  'minimumCells': published_summary['config']['minimumReferenceCells'],
                                  'minimumCoverage': published_summary['config']['minimumReferenceCoverage'],
                                  'contemporaryLandCoverMatching': 'NOT_ESTABLISHED',
                                  'elevationMatching': 'NOT_ESTABLISHED', 'coastalDistanceMatching': 'NOT_ESTABLISHED'},
            'comparabilityStatus': 'PARTIAL', 'taskStatus': 'blocked', 'TH014Eligible': False,
            'reviewStatus': 'PENDING', 'independentValidation': 'NOT_PERFORMED', 'operationalUse': False,
            'requiredDecisions': [
                'Scientifically approve variables, source representativeness, temporal support, weather grouping and exclusion rules; no new numerical thresholds are supplied by this audit.',
                'Review all five acquisition conditions against those rules and record which scenes qualify.',
                'Confirm continued approved urban-relative alternative; genuine matched-reference use requires contemporary matching evidence and separate scientific approval.',
                'Retain exploratory labels; independent LST validation remains a separate operational-publication gate.']}
