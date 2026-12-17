"""A05 areal allocation of population COUNTS; never actual occupancy or heat risk.

Pure bounded metric-geometry core. Real execution requires licensed, dated count
data and the project's scientific execution/release gates. No real data supplied.
"""
import math
from shapely.geometry import shape
from shapely.strtree import STRtree

VERSION = '1.0.0'


def allocate_counts(sources, targets, metadata):
    if metadata.get('semanticType') != 'POPULATION_COUNT' or metadata.get('crs') != 'EPSG:32640':
        raise ValueError('Explicit population counts and metric EPSG:32640 support required; density is not a count')
    if any(not isinstance(metadata.get(k), str) or not metadata[k].strip() for k in ('sourceId','sourceTimestamp','license','nativeResolution')):
        raise ValueError('Dated licensed original population lineage and native resolution required')
    if not 0 < len(sources) <= 2500 or not 0 < len(targets) <= 2500:
        raise ValueError('Bounded source and target grids required')
    def geometries(records):
        ids = [r['id'] for r in records]
        if len(set(ids)) != len(ids):
            raise ValueError('Unique grid cell identities required')
        geoms = [shape(r['geometry']) for r in records]
        if any(g.is_empty or not g.is_valid or g.geom_type not in ('Polygon','MultiPolygon') or not math.isfinite(g.area) or g.area <= 0 for g in geoms):
            raise ValueError('Valid positive-area metric cell geometries required')
        tree = STRtree(geoms)
        for index, geom in enumerate(geoms):
            if any(index < other and geom.intersection(geoms[other]).area > 0 for other in tree.query(geom)):
                raise ValueError('Overlapping cells would double count population')
        return geoms, tree
    source_geoms, source_tree = geometries(sources)
    target_geoms, _ = geometries(targets)
    for cell in sources:
        value = cell['count']
        if value is None:
            if not isinstance(cell.get('nullReason'), str) or not cell['nullReason']:
                raise ValueError('Missing population count requires original reason')
        elif isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value) or value < 0 or cell.get('nullReason') is not None:
            raise ValueError('Finite nonnegative counts required; missing is null, never zero')
    cells, all_contributions = [], []
    for target, geom in zip(targets, target_geoms):
        covered, unknown, contributions = [], [], []
        for index in source_tree.query(geom):
            area = geom.intersection(source_geoms[index]).area
            if area <= 0:
                continue
            covered.append(area)
            if sources[index]['count'] is None:
                unknown.append(area)
            else:
                contributions.append(sources[index]['count'] * area / source_geoms[index].area)
        covered_area, unknown_area = math.fsum(covered), math.fsum(unknown)
        known = math.fsum(contributions)
        # isclose is arithmetic tolerance only, not a scientific coverage cutoff.
        reason = ('NO_POPULATION_COVERAGE' if not covered else 'MISSING_SOURCE_COUNTS' if unknown else
                  'PARTIAL_POPULATION_COVERAGE' if not math.isclose(covered_area, geom.area, rel_tol=1e-9, abs_tol=1e-8) else None)
        cells.append({'cellId':target['id'], 'residentialPopulationProxy':None if reason else known,
                      'knownContribution':known, 'nullReason':reason,
                      'coveredAreaFraction':covered_area/geom.area, 'missingCountAreaM2':unknown_area})
        all_contributions.append(known)
    total = math.fsum(c['count'] for c in sources if c['count'] is not None)
    allocated = math.fsum(all_contributions)
    return {'algorithm':{'id':'POPULATION_COUNT_ALLOCATION','version':VERSION}, 'evidenceClass':'MODELLED',
            'label':'Residential population proxy; not actual occupancy', 'sourceMetadata':dict(metadata),
            'cells':cells, 'knownSourceTotal':total, 'allocatedKnownTotal':allocated,
            'unallocatedKnownTotal':total-allocated,
            'missingSourceCells':sum(c['count'] is None for c in sources),
            'scientificValidation':'NOT_PERFORMED',
            'limitations':['Uniform within-source-cell density is an allocation assumption.',
                           'Fractional counts are proxies, not observed persons at satellite overpass.',
                           'Unknown coverage/counts are not zero; no occupancy, person-hours or personal risk.']}
