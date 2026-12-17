"""Versioned catalogue of explicitly tagged OSM objects from retained originals."""
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import tempfile
import uuid
from shapely.geometry import shape, mapping
from acquisition import Acquirer, AcquisitionInvalid, canonical
from tile_verification import read_verified

VERSION = '1.0.0'
MAX_BYTES = 16 * 1024 * 1024
CATEGORIES = ['BUILDING', 'SCHOOL', 'HOSPITAL', 'BUS_STOP', 'PARK', 'PEDESTRIAN_PATH', 'ROAD', 'OTHER']
LIMITATIONS = [
    'Current OSM context snapshot; completeness UNKNOWN and historicalAlignment false.',
    'Missing mapped objects do not establish confirmed absence; counts are mapped records, not occupancy or population.',
    'Categories reflect source tags, not verified use, canopy, building height or heat exposure.',
    'Original intersecting geometries are retained; complete ways may extend outside the approved AOI.',
    'Scientific review PENDING; independent validation NOT_PERFORMED.'
]


def categories(tags, geometry_type):
    result = []
    if tags.get('building') not in (None, 'no'): result.append('BUILDING')
    if tags.get('amenity') == 'school': result.append('SCHOOL')
    if tags.get('amenity') == 'hospital' or tags.get('healthcare') == 'hospital': result.append('HOSPITAL')
    if tags.get('highway') == 'bus_stop' or (tags.get('public_transport') in ('platform', 'stop_position') and tags.get('bus') == 'yes'): result.append('BUS_STOP')
    if tags.get('leisure') == 'park': result.append('PARK')
    if geometry_type in ('LineString', 'MultiLineString'):
        if tags.get('highway') in ('footway', 'path', 'pedestrian', 'steps'): result.append('PEDESTRIAN_PATH')
        elif tags.get('highway') is not None: result.append('ROAD')
    return result or ['OTHER']


def coordinate_count(value):
    if not isinstance(value, (list, tuple)) or not value: raise ValueError('Invalid coordinates')
    if isinstance(value[0], (int, float)):
        if len(value) != 2 or not all(isinstance(n, (int, float)) and math.isfinite(n) for n in value) or not -180 <= value[0] <= 180 or not -90 <= value[1] <= 90:
            raise ValueError('Invalid WGS84 coordinates')
        return 1
    return sum(coordinate_count(v) for v in value)


def calculate(storage, bucket, project, snapshot, heartbeat=lambda: None):
    source = snapshot['contextInput']
    metadata = source['metadata']
    if metadata.get('license') != 'ODbL-1.0' or not metadata.get('timestamp') or not metadata.get('attribution'):
        raise AcquisitionInvalid('OSM snapshot time, licence and attribution required')
    document = json.loads(read_verified(storage, bucket, project, source, MAX_BYTES))
    features = document.get('features')
    if document.get('type') != 'FeatureCollection' or not isinstance(features, list) or len(features) > 20000:
        raise AcquisitionInvalid('Bounded OSM FeatureCollection required')
    aoi = shape(snapshot['geometry'])
    objects, seen, excluded = {}, {}, Counter()
    for feature in features:
        heartbeat()
        tags = feature.get('properties') or {}
        kind, identifier, version = tags.get('@type'), tags.get('@id'), tags.get('@version')
        if kind not in ('node', 'way', 'relation') or type(identifier) is not int or identifier <= 0 or type(version) is not int or version <= 0:
            raise AcquisitionInvalid('Stable OSM type, positive source ID and version required')
        source_id = f'osm:{kind}:{identifier}'
        if source_id in seen:
            previous = seen[source_id]
            if previous['properties'] != feature['properties']:
                raise AcquisitionInvalid('Conflicting duplicate source identity')
            if canonical(previous['geometry']) == canonical(feature['geometry']):
                excluded['DUPLICATE_SOURCE_ID'] += 1
                continue
            left, right = shape(previous['geometry']), shape(feature['geometry'])
            # osmium exports closed ways as both lines and areas. Collapse only an
            # exact same-tag boundary/area pair; choose the original area geometry.
            polygon, line = (feature, left) if right.geom_type in ('Polygon', 'MultiPolygon') else (previous, right)
            area = shape(polygon['geometry'])
            if line.geom_type not in ('LineString', 'MultiLineString') or not area.is_valid or not line.equals(area.boundary):
                raise AcquisitionInvalid('Conflicting duplicate source geometry')
            seen[source_id] = polygon
            excluded['DUPLICATE_SOURCE_REPRESENTATION'] += 1
            continue
        seen[source_id] = feature
    for source_id, feature in sorted(seen.items()):
        heartbeat()
        tags = feature['properties']
        kind, identifier, version = tags['@type'], tags['@id'], tags['@version']
        geometry = feature.get('geometry')
        try:
            if not geometry or geometry.get('type') not in ('Point', 'MultiPoint', 'LineString', 'MultiLineString', 'Polygon', 'MultiPolygon'):
                raise ValueError('Unsupported geometry')
            if coordinate_count(geometry['coordinates']) > 100000: raise ValueError('Geometry exceeds vertex quota')
            geom = shape(geometry)
            if geom.is_empty or not geom.is_valid: raise ValueError('Invalid geometry')
        except (ValueError, TypeError, KeyError):
            excluded['INVALID_OR_UNSUPPORTED_GEOMETRY'] += 1
            continue
        if not geom.intersects(aoi):
            excluded['OUTSIDE_APPROVED_AOI'] += 1
            continue
        timestamp = tags.get('@timestamp')
        try:
            if isinstance(timestamp, (int, float)) and not isinstance(timestamp, bool):
                updated = datetime.fromtimestamp(timestamp, timezone.utc).isoformat()
            else:
                date = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                if date.utcoffset() is None: raise ValueError('Timezone required')
                updated = date.astimezone(timezone.utc).isoformat()
        except (ValueError, TypeError, AttributeError, OverflowError, OSError):
            updated = None
        objects[source_id] = {
            'id': str(uuid.uuid5(uuid.NAMESPACE_URL, f'https://www.openstreetmap.org/{kind}/{identifier}')),
            'sourceId': source_id, 'sourceVersion': version,
            'sourceUpdatedAt': updated, 'timestampNullReason': None if updated else 'SOURCE_TIMESTAMP_UNAVAILABLE',
            'categories': categories(tags, geom.geom_type), 'geometry': mapping(geom), 'tags': tags,
            'sourceAssetId': source['id'], 'sourceRunId': snapshot['sourceRunId'], 'sourceSha256': source['sha256']}
    records = [objects[k] for k in sorted(objects)]
    counts = Counter(c for o in records for c in o['categories'])
    summary = {'objectCount': len(records), 'inputFeatureCount': len(features), 'excluded': dict(sorted(excluded.items())),
               'categoryCounts': {c: counts[c] for c in CATEGORIES}, 'snapshotAt': metadata['timestamp'],
               'sourceAssetId': source['id'], 'sourceRunId': snapshot['sourceRunId'], 'sourceSha256': source['sha256'],
               'originalSha256': metadata.get('originalSha256'), 'license': metadata['license'],
               'licenseUrl': metadata.get('licenseUrl'), 'attribution': metadata['attribution'],
               'completeness': 'UNKNOWN', 'historicalAlignment': False, 'reviewStatus': 'PENDING',
               'independentValidation': 'NOT_PERFORMED', 'evidenceClass': 'OBSERVED', 'limitations': LIMITATIONS}
    return {'objects': records, 'summary': summary}


class UrbanObjectRunner:
    def __init__(self, storage, bucket, project, heartbeat):
        self.storage, self.bucket, self.project, self.heartbeat = storage, bucket, project, heartbeat
        self.progress = 0

    def run(self, snapshot):
        catalogue = calculate(self.storage, self.bucket, self.project, snapshot, self.heartbeat)
        self.progress = 70
        raw = canonical(catalogue).encode()
        if len(raw) > MAX_BYTES: raise AcquisitionInvalid('Catalogue exceeds bounded publication quota')
        with tempfile.TemporaryDirectory(prefix='therma-objects-') as directory:
            path = Path(directory)/'urban-objects.json'
            path.write_bytes(raw)
            metadata = {'algorithm': {'id': 'URBAN_OBJECTS', 'version': VERSION},
                        'aoiVersionId': snapshot['aoiVersionId'], 'geometrySha256': snapshot['geometrySha256'],
                        **catalogue['summary']}
            asset = Acquirer(self.storage, self.bucket, self.project, self.heartbeat).blob(
                path, 'URBAN_OBJECTS', 'osm-urban-objects-v1', snapshot['runId'], path.name, metadata)
        self.progress = 80
        return {'schemaVersion': 1, 'dataMode': 'REAL', 'provider': 'URBAN_OBJECTS', 'evidenceClass': 'OBSERVED',
                'reviewStatus': 'PENDING', 'assets': [asset], 'summary': catalogue['summary'],
                'status': 'CONTEXT_ONLY', 'completedAt': datetime.now(timezone.utc).isoformat(), 'limitations': LIMITATIONS}


def verify_objects(storage, bucket, project, manifest):
    """Reproduce source identity, geometry, tags and scope before atomic publication."""
    expected = calculate(storage, bucket, project, manifest)
    result = manifest['result']
    if len(result['assets']) != 1 or result['assets'][0]['asset'] != 'urban-objects.json':
        raise ValueError('Exact catalogue artifact required')
    stored = json.loads(read_verified(storage, bucket, project, result['assets'][0], MAX_BYTES))
    if canonical(stored) != canonical(expected) or canonical(result['summary']) != canonical(expected['summary']):
        raise ValueError('Catalogue differs from reproduced original')
    return expected['objects']
