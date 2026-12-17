"""A05 1.1.0: equal-area allocation, reusing retained 1.0.0 validation and contract."""
import math
from pyproj import Transformer
from shapely.geometry import mapping, shape
from shapely.ops import transform
from shapely.strtree import STRtree
from population import allocate_counts as validate_metric_counts
_TO_UTM = Transformer.from_crs(6933, 32640, always_xy=True).transform


def allocate_counts(sources, targets, metadata):
    if metadata.get('crs') != 'EPSG:6933':
        raise ValueError('EPSG:6933 equal-area population support required')
    def metric(records):
        return [{**r, 'geometry': mapping(transform(_TO_UTM, shape(r['geometry'])))} for r in records]
    if not 0 < len(targets) <= 2500 or len({t['id'] for t in targets}) != len(targets):
        raise ValueError('Bounded unique equal-area target identities required')
    target_geoms = [shape(t['geometry']) for t in targets]
    if any(g.is_empty or not g.is_valid or g.geom_type not in ('Polygon','MultiPolygon') or not math.isfinite(g.area) or g.area <= 0 for g in target_geoms):
        raise ValueError('Valid positive-area equal-area targets required')
    target_tree = STRtree(target_geoms)
    for index, geom in enumerate(target_geoms):
        if any(index < other and geom.intersection(target_geoms[other]).area > 0 for other in target_tree.query(geom)):
            raise ValueError('Overlapping equal-area targets would double count population')
    # Reuse native-source lineage/count/grid checks in their required actual UTM CRS.
    # Validate analytical targets in EPSG:6933: reprojection can collapse valid slivers.
    result = validate_metric_counts(metric(sources), metric(sources[:1]), {**metadata, 'crs': 'EPSG:32640'})
    geometries = [shape(r['geometry']) for r in sources]; tree = STRtree(geometries)
    cells = []; contributions = []
    for target in targets:
        geom = shape(target['geometry']); covered = []; unknown = []; known = []
        for index in tree.query(geom):
            area = geom.intersection(geometries[index]).area
            if area <= 0:continue
            covered.append(area)
            if sources[index]['count'] is None:unknown.append(area)
            else:known.append(sources[index]['count'] * area / geometries[index].area)
        supported = math.fsum(covered); missing = math.fsum(unknown); value = math.fsum(known)
        reason = ('NO_POPULATION_COVERAGE' if not covered else 'MISSING_SOURCE_COUNTS' if unknown else
                  'PARTIAL_POPULATION_COVERAGE' if not math.isclose(supported, geom.area, rel_tol=1e-9, abs_tol=1e-8) else None)
        cells.append({'cellId': target['id'], 'residentialPopulationProxy': None if reason else value,
                      'knownContribution': value, 'nullReason': reason, 'coveredAreaFraction': supported/geom.area, 'missingCountAreaM2': missing})
        contributions.append(value)
    allocated = math.fsum(contributions)
    result.update(algorithm={'id':'POPULATION_COUNT_ALLOCATION','version':'1.1.0','areaCrs':'EPSG:6933'},
                  sourceMetadata=dict(metadata),cells=cells,allocatedKnownTotal=allocated,
                  unallocatedKnownTotal=result['knownSourceTotal']-allocated)
    return result
