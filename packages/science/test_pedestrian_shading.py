"""Independent metric fixtures for software correctness."""
import pytest
from shapely.geometry import GeometryCollection, Polygon, LineString, MultiLineString, box, mapping
from shapely.ops import unary_union
import pedestrian_shading as pedestrian

REGION = box(0, 0, 100, 100)
LINE = LineString([(0, 50), (100, 50)])


def path(geometry, identity='one', grade=None):
    return {'id': identity, 'sourceId': 'synthetic:' + identity,
            'geometry': mapping(geometry), 'gradeExclusion': grade}


@pytest.fixture(autouse=True)
def metric_fixture(monkeypatch):
    monkeypatch.setattr(pedestrian, 'FORWARD', lambda x, y: (x, y))
    monkeypatch.setattr(pedestrian, 'feature', lambda g, p: {'geometry': mapping(g), 'properties': p})


def analyse(paths, shadow, requested=REGION, supported=REGION, reason=None, footprint=Polygon()):
    return pedestrian.analyse(paths, requested, supported, footprint, shadow, reason, True)


def test_partial_metric_intersection_and_union_of_overlapping_shadows():
    shadow = unary_union([box(10, 40, 45, 60), box(30, 40, 60, 60)])
    result = analyse([path(LINE)], shadow)
    assert result['mappedLengthM'] == 100
    assert result['modelledShadedLengthM'] == 50
    assert result['modelledShadedFraction'] == .5
    assert result['unresolvedLengthM'] == 50


def test_duplicate_partial_overlap_and_reversed_multipart_preserve_ids():
    multipart = MultiLineString([[(80, 50), (20, 50)], [(40, 60), (60, 60)]])
    result = analyse([path(LINE), path(LINE.reverse(), 'two'), path(multipart, 'three')], box(0, 49, 40, 51))
    assert result['mappedLengthM'] == 120
    assert result['modelledShadedLengthM'] == 40
    assert {f['properties']['id'] for f in result['infrastructureLayer']['features']} == {'one', 'two', 'three'}
    assert result['infrastructureLayer']['features'][2]['properties']['modelledShadedLengthM'] == 20


def test_requested_and_aoi_clipping_preserve_unresolved_beyond_aoi():
    result = analyse([path(LINE)], box(50, 40, 70, 60), box(20, 30, 90, 60), box(40, 30, 80, 60))
    assert result['mappedLengthM'] == 70
    assert result['aoiMappedLengthM'] == result['supportedLengthM'] == 40
    assert result['modelledShadedLengthM'] == 20
    assert result['unresolvedLengthM'] == 50


def test_touch_is_valid_zero_but_missing_projection_and_grade_are_unsupported():
    zero = analyse([path(LINE)], box(100, 50, 110, 60))
    assert zero['status'] == 'PARTIAL'
    assert zero['modelledShadedLengthM'] == zero['modelledShadedFraction'] == 0
    assert not zero['shadedLayer']['features']
    night = analyse([path(LINE)], None, reason='SUN_BELOW_HORIZON')
    assert night['nullReason'] == 'SUN_BELOW_HORIZON'
    assert night['modelledShadedLengthM'] is None and night['unresolvedLengthM'] == 100
    grade = analyse([path(LINE, grade='BRIDGE')], REGION)
    assert grade['nullReason'] == 'NO_FLAT_REFERENCE_PEDESTRIAN_LINES'
    assert grade['aoiMappedLengthM'] == 100 and grade['supportedLengthM'] == 0
    assert grade['infrastructureLayer']['features'][0]['properties']['nullReason'] == 'BRIDGE'
    assert analyse([], REGION)['nullReason'] == 'NO_MAPPED_PEDESTRIAN_LINES'


def test_self_overlap_and_bounded_geometry(monkeypatch):
    overlap = LineString([(0, 50), (100, 50), (50, 50)])
    assert analyse([path(overlap)], REGION)['mappedLengthM'] == 100
    monkeypatch.setattr(pedestrian, 'MAX_VERTICES', 2)
    with pytest.raises(pedestrian.Unsupported, match='PEDESTRIAN_PATH_COMPLEXITY_LIMIT'):
        analyse([path(overlap)], REGION)


def test_mapped_ground_mask_remains_unresolved():
    footprint = box(40, 40, 60, 60)
    result = analyse([path(LINE)], REGION.difference(footprint), footprint=footprint)
    assert result['mappedLengthM'] == result['aoiMappedLengthM'] == 100
    assert result['supportedLengthM'] == result['modelledShadedLengthM'] == 80
    assert result['unresolvedLengthM'] == 20
    assert sum(pedestrian.shape(f['geometry']).length for f in result['unresolvedLayer']['features']) == 20
    edge = LineString([(40, 40), (60, 40)])
    edge_result = analyse([path(edge)], REGION, footprint=footprint)
    assert edge_result['supportedLengthM'] == 0
    assert edge_result['unresolvedLengthM'] == 20


def test_polygon_clip_boundary_remnants_do_not_create_shaded_length():
    boundary_only = LineString([(40, 50), (70, 50)])
    shadow = GeometryCollection([box(0, 40, 20, 60), boundary_only])
    result = analyse([path(LINE)], shadow)
    assert result['modelledShadedLengthM'] == 20
    assert result['unresolvedLengthM'] == 80
