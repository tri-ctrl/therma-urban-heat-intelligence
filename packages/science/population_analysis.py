"""Area-weighted native-count summaries and single-date descriptive LST overlap."""
import math
from shapely.geometry import mapping, shape
from shapely.ops import transform
from pyproj import Transformer
_TO_WGS84 = Transformer.from_crs(6933, 4326, always_xy=True).transform
from population_equal_area import allocate_counts
from population_source import PROJECT, PRODUCT

METHOD = {'id': 'POPULATION_COUNT_ALLOCATION', 'version': '1.1.0', 'areaCrs': 'EPSG:6933',
          'assumption': 'Uniform density within each complete native population footprint; projected shared-corner edges are straight chords',
          'analysisResolution': 'Native population footprints intersected with selection and individual 100 m thermal cells; no count interpolation',
          'numericalTolerance': '1e-8 persons absolute / 1e-9 relative; not statistical uncertainty'}
LIMITATIONS = [
    'Modelled residential population reference year2020; not actual occupancy or people present at satellite overpass.',
    'Population2020 and selected later LST observation have different reference dates; facilities/optical data have independent dates.',
    'Descriptive spatial overlap only. LST is observed surface temperature, not air temperature, UTCI or personal heat exposure.',
    'No medical vulnerability, validated health risk, arbitrary risk score or persistence-based exposure claim.',
    'Joint coverage uses accepted published 100m thermal cell footprints; original within-cell QA fractions remain in thermal evidence and no subcell QA location is inferred.',
    'NoData and outside coverage are unknown; no extrapolation. Statistical uncertainty unknown; validation NOT_PERFORMED.',
    PRODUCT['restrictionReason']]


def summarize(cells, geometry, thermal=None, input_crs='EPSG:4326', data_mode='REAL'):
    if data_mode not in ('REAL', 'SYNTHETIC'):
        raise ValueError('Explicit data mode required')
    if input_crs not in ('EPSG:4326', 'EPSG:6933', 'EPSG:32640'):
        raise ValueError('Supported selection CRS required')
    region = shape(geometry)
    if input_crs == 'EPSG:4326':
        region = transform(PROJECT, region)
    elif input_crs == 'EPSG:32640':
        region = transform(Transformer.from_crs(32640, 6933, always_xy=True).transform, region)
    if region.geom_type not in ('Polygon', 'MultiPolygon') or region.is_empty or not region.is_valid or not math.isfinite(region.area) or region.area <= 0 or region.area > 25000000:
        raise ValueError('Valid bounded positive-area population selection required')
    meta = {**PRODUCT, 'crs': 'EPSG:6933', 'sourceId': PRODUCT['productId'], 'sourceTimestamp': '2020'}
    result = allocate_counts(cells, [{'id': 'selection', 'geometry': mapping(region)}], meta)
    cell = result['cells'][0]
    supported = cell['coveredAreaFraction'] * region.area
    valid = max(0., supported - cell['missingCountAreaM2'])
    known = cell['knownContribution']
    summary = {'evidenceClass': 'MODELLED', 'dataMode': data_mode, 'reviewStatus': 'PENDING', 'independentValidation': 'NOT_PERFORMED',
               'populationReferenceYear': 2020, 'method': METHOD, 'sourceProduct': PRODUCT,
               'requestedAreaM2': region.area, 'supportedAreaM2': supported, 'validAreaM2': valid,
               'validCoverageFraction': min(1., valid / region.area), 'noDataAreaM2': cell['missingCountAreaM2'],
               'outsideSourceAreaM2': max(0., region.area - supported), 'knownContribution': known if valid > 0 else None,
               'estimatedPopulationOnValidSupport': known if valid > 0 else None,
               'residentialPopulationProxy': cell['residentialPopulationProxy'], 'nullReason': cell['nullReason'],
               'densityPerKm2ValidSupport': known / valid * 1e6 if valid > 0 else None,
               'densityPerKm2WholeSelection': cell['residentialPopulationProxy'] / region.area * 1e6 if cell['residentialPopulationProxy'] is not None else None,
               'statisticalUncertainty': None, 'uncertaintyNullReason': 'NO_LOCAL_POPULATION_VALIDATION',
               'conservation': {k: result[k] for k in ('knownSourceTotal', 'allocatedKnownTotal', 'unallocatedKnownTotal')},
               'thermalOverlap': None, 'thermalNullReason': 'NO_SINGLE_LST_OBSERVATION_SELECTED', 'limitations': LIMITATIONS}
    if thermal is not None:
        if len(thermal) > 2500:
            raise ValueError('Thermal selection exceeds 2500 cells; no truncation')
        targets = []
        temperatures = {}
        for t in thermal:
            if t['value'] is None:
                continue
            value = t['value']
            if isinstance(value, bool) or not math.isfinite(value):
                raise ValueError('Finite individual LST values required')
            footprint = shape(t['geometry'])
            if t.get('crs') == 'EPSG:32640':
                footprint = transform(Transformer.from_crs(32640, 6933, always_xy=True).transform, footprint)
            if footprint.is_empty or not footprint.is_valid:
                raise ValueError('Valid thermal footprint required')
            intersection = footprint.intersection(region)
            if intersection.area <= 0:
                continue
            targets.append({'id': t['id'], 'geometry': mapping(intersection)})
            temperatures[t['id']] = value
        overlap = allocate_counts(cells, targets, meta) if targets else None
        weighted, population, joint_areas, distribution = [], [], [], []
        if overlap:
            for target, allocation in zip(targets, overlap['cells']):
                area = max(0., allocation['coveredAreaFraction'] * shape(target['geometry']).area - allocation['missingCountAreaM2'])
                joint_areas.append(area)
                if area <= 0:
                    continue
                p = allocation['knownContribution']; temp = temperatures[target['id']]
                population.append(p); weighted.append(p * temp)
                distribution.append({'thermalCellId': target['id'], 'observedSurfaceTemperatureC': temp,
                                     'estimatedPopulationOnJointSupport': p, 'jointValidAreaM2': area, 'geometry': mapping(transform(_TO_WGS84, shape(target['geometry'])))})
        denominator = math.fsum(population); joint_area = math.fsum(joint_areas)
        summary['thermalNullReason'] = None if joint_area > 0 else 'NO_JOINT_VALID_SUPPORT'
        summary['thermalOverlap'] = {'populationWeightedObservedSurfaceTemperatureC': math.fsum(weighted) / denominator if denominator > 0 else None,
                                     'weightedTemperatureNullReason': None if denominator > 0 else 'NO_POSITIVE_POPULATION_ON_JOINT_SUPPORT',
                                     'populationOnJointSupport': denominator if joint_area > 0 else None,
                                     'jointValidAreaM2': joint_area, 'jointCoverageFraction': min(1., joint_area / region.area),
                                     'populationOutsideJointSupport': max(0., known - denominator) if valid > 0 else None,
                                     'distribution': distribution, 'interpretation': 'DESCRIPTIVE_SINGLE_DATE_SPATIAL_OVERLAP_ONLY'}
    return summary
