"""Explicit SYNTHETIC OSM fixtures; no real inventory or scientific validation."""
from copy import deepcopy
import hashlib
import io
import json
import pytest
from acquisition import canonical, AcquisitionInvalid
from urban_objects import calculate, categories, verify_objects

class Storage:
    def __init__(self): self.blobs = {}
    def get_object(self, Bucket, Key): return {'Body': io.BytesIO(self.blobs[Key])}


def fixture(features=None):
    point = {'type': 'Point', 'coordinates': [54.405, 24.405]}
    def feature(kind, identifier, tags=None, geometry=None):
        return {'type': 'Feature', 'properties': {'@type': kind, '@id': identifier, '@version': 2, '@timestamp': 1690000000, **(tags or {})}, 'geometry': geometry or point}
    features = features if features is not None else [
        feature('node', 1, {'amenity': 'school', 'building': 'yes', 'name': 'Synthetic fixture'}),
        feature('way', 1, {'highway': 'footway'}, {'type': 'LineString', 'coordinates': [[54.39,24.405],[54.405,24.405]]}),
        feature('relation', 1, {'leisure': 'park'}),
        feature('node', 2, {}, {'type': 'Point', 'coordinates': [39,21]})]
    raw = canonical({'type': 'FeatureCollection', 'features': features}).encode()
    sha = hashlib.sha256(raw).hexdigest(); storage = Storage(); storage.blobs['projects/p/acquired/'+sha] = raw
    snapshot = {'sourceRunId': 'source-run', 'geometry': {'type': 'Polygon', 'coordinates': [[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.41],[54.4,24.4]]]},
                'contextInput': {'id': 'source-asset', 'sha256': sha, 'byte_size': len(raw), 'metadata': {'license': 'ODbL-1.0', 'timestamp': '2026-12-03T23:00:51Z', 'attribution': 'OpenStreetMap contributors'}}}
    return storage, snapshot, features


def test_stable_identity_categories_scope_complete_geometry_and_lineage():
    storage, snapshot, features = fixture()
    result = calculate(storage, 'b', 'p', snapshot)
    assert len(result['objects']) == 3
    assert len({o['id'] for o in result['objects']}) == 3  # Same numeric ID across all OSM types.
    assert result['objects'][0]['categories'] == ['BUILDING', 'SCHOOL']
    assert result['objects'][-1]['geometry']['coordinates'][0][0] == 54.39  # Crossing way remains complete.
    assert result['objects'][0]['tags']['@version'] == 2
    assert result['summary']['excluded'] == {'OUTSIDE_APPROVED_AOI': 1}
    assert result['summary']['completeness'] == 'UNKNOWN'
    assert not result['summary']['historicalAlignment']
    assert result['summary']['independentValidation'] == 'NOT_PERFORMED'
    other, snap, _ = fixture(list(reversed(features)))
    assert calculate(other, 'b', 'p', snap)['objects'] == [{**o, 'sourceSha256': snap['contextInput']['sha256']} for o in result['objects']]
    features[0]['properties']['@version'] = 3
    other, snap, _ = fixture(features)
    assert calculate(other, 'b', 'p', snap)['objects'][0]['id'] == result['objects'][0]['id']


def test_duplicate_invalid_geometry_and_missing_timestamp_are_explicit():
    _, _, features = fixture()
    features.append(deepcopy(features[0]))
    features[1]['geometry'] = {'type': 'LineString', 'coordinates': [[54.4,24.4],[float('nan'),24.4]]}
    features[2]['properties'].pop('@timestamp')
    storage, snapshot, _ = fixture(features)
    result = calculate(storage, 'b', 'p', snapshot)
    assert result['summary']['excluded'] == {'DUPLICATE_SOURCE_ID': 1, 'INVALID_OR_UNSUPPORTED_GEOMETRY': 1, 'OUTSIDE_APPROVED_AOI': 1}
    assert result['objects'][1]['sourceUpdatedAt'] is None
    assert result['objects'][1]['timestampNullReason'] == 'SOURCE_TIMESTAMP_UNAVAILABLE'
    features[-1]['properties']['@version'] = 99
    storage, snapshot, _ = fixture(features)
    with pytest.raises(AcquisitionInvalid, match='Conflicting'): calculate(storage, 'b', 'p', snapshot)
    features[-1]['properties']['@id'] = None
    storage, snapshot, _ = fixture(features)
    with pytest.raises(AcquisitionInvalid, match='Stable'): calculate(storage, 'b', 'p', snapshot)


def test_explicit_tag_rules_do_not_infer_occupancy_canopy_or_unmapped_facilities():
    assert categories({'amenity': 'hospital'}, 'Point') == ['HOSPITAL']
    assert categories({'highway': 'bus_stop'}, 'Point') == ['BUS_STOP']
    assert categories({'public_transport': 'platform', 'train': 'yes'}, 'Point') == ['OTHER']
    assert categories({'highway': 'secondary'}, 'LineString') == ['ROAD']
    assert categories({'building': 'no', 'natural': 'tree'}, 'Point') == ['OTHER']


def test_source_and_output_corruption_reproduction_and_cancellation():
    storage, snapshot, _ = fixture()
    expected = calculate(storage, 'b', 'p', snapshot)
    raw = canonical(expected).encode(); sha = hashlib.sha256(raw).hexdigest(); storage.blobs['projects/p/acquired/'+sha] = raw
    result = {'summary': expected['summary'], 'assets': [{'asset': 'urban-objects.json', 'sha256': sha, 'byteSize': len(raw)}]}
    manifest = {**snapshot, 'result': result}
    assert verify_objects(storage, 'b', 'p', manifest) == expected['objects']
    result['summary'] = {**expected['summary'], 'historicalAlignment': True}
    with pytest.raises(ValueError, match='reproduced'): verify_objects(storage, 'b', 'p', manifest)
    result['summary'] = expected['summary']; storage.blobs['projects/p/acquired/'+sha] = raw+b' '
    with pytest.raises(ValueError): verify_objects(storage, 'b', 'p', manifest)
    def cancel(): raise RuntimeError('Cancelled fixture')
    with pytest.raises(RuntimeError, match='Cancelled'): calculate(storage, 'b', 'p', snapshot, cancel)
    storage.blobs['projects/p/acquired/'+snapshot['contextInput']['sha256']] = b'{}'
    with pytest.raises(ValueError): calculate(storage, 'b', 'p', snapshot)


def test_same_tag_closed_way_line_area_pair_collapses_stably_and_preserves_original_area():
    _, _, features = fixture()
    line = {'type': 'LineString', 'coordinates': [[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.41],[54.4,24.4]]}
    polygon = {'type': 'MultiPolygon', 'coordinates': [[line['coordinates']]]}
    features[1]['geometry'] = line
    area = deepcopy(features[1]); area['id'] = 'exported-area'; area['geometry'] = polygon
    features.append(area)
    storage, snapshot, _ = fixture(features)
    result = calculate(storage, 'b', 'p', snapshot)
    assert result['summary']['objectCount'] == 3
    assert result['summary']['excluded']['DUPLICATE_SOURCE_REPRESENTATION'] == 1
    assert canonical(result['objects'][-1]['geometry']) == canonical(polygon)
    storage, snapshot, _ = fixture(list(reversed(features)))
    result['summary']['sourceSha256'] = snapshot['contextInput']['sha256']
    for record in result['objects']: record['sourceSha256'] = snapshot['contextInput']['sha256']
    assert canonical(calculate(storage, 'b', 'p', snapshot)) == canonical(result)
    features[-1]['geometry'] = deepcopy(features[-1]['geometry'])
    features[-1]['geometry']['coordinates'][0][0][1] = [54.42,24.4]
    storage, snapshot, _ = fixture(features)
    with pytest.raises(AcquisitionInvalid, match='geometry'): calculate(storage, 'b', 'p', snapshot)
