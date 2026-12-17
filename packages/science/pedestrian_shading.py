"""Partial, same-instant pedestrian line intersection with supported flat-ground shadows."""
from shapely import get_num_coordinates, prepare
from shapely.geometry import MultiLineString, Polygon, shape
from shapely.ops import transform, unary_union

from building_shadows import FORWARD, Unsupported, fc, feature

MAX_PATHS = 2000
MAX_VERTICES = 50000
MAX_OUTPUT_VERTICES = 125000


def linear_parts(geometry):
    if geometry.is_empty:
        return []
    if geometry.geom_type == 'LineString':
        return [geometry] if geometry.length > 0 else []
    if geometry.geom_type in ('MultiLineString', 'GeometryCollection'):
        return [line for part in geometry.geoms for line in linear_parts(part)]
    return []


def merged_lines(geometries):
    parts = [line for geometry in geometries for line in linear_parts(geometry)]
    return unary_union(parts) if parts else MultiLineString()


def clip_lines(lines, region):
    if region.covers(lines):
        return lines
    if not region.intersects(lines):
        return MultiLineString()
    return merged_lines([lines.intersection(region)])


def outside(lines, region):
    if not region.intersects(lines):
        return lines
    if region.covers(lines):
        return MultiLineString()
    return lines.difference(region)


def area_shadow(geometry):
    # Reuse the building engine's areal ground result. Boundary-only remnants from
    # polygon clipping do not represent an additional shaded area.
    if geometry.geom_type in ('Polygon', 'MultiPolygon'):
        return geometry
    if geometry.geom_type == 'GeometryCollection':
        return unary_union([area_shadow(part) for part in geometry.geoms])
    return Polygon()


def measurements(mapped, inside, eligible, shadow, shadow_reason):
    supported = eligible.length if shadow is not None else 0.0
    reason = ('NO_MAPPED_PEDESTRIAN_LINES' if mapped.length == 0 else
              'NO_MAPPED_LINES_WITHIN_AOI' if inside.length == 0 else
              shadow_reason if shadow is None else
              'NO_FLAT_REFERENCE_PEDESTRIAN_LINES' if supported == 0 else None)
    shaded = clip_lines(eligible, shadow) if reason is None else MultiLineString()
    # Difference on lines preserves point contacts as zero length. Derive the displayed
    # unresolved length from the same measure to retain conservation within float tolerance.
    shaded_length = min(supported, shaded.length) if reason is None else None
    return ({
        'status': 'PARTIAL' if reason is None else 'UNSUPPORTED', 'nullReason': reason,
        'mappedLengthM': mapped.length, 'aoiMappedLengthM': inside.length,
        'flatReferenceLengthM': eligible.length, 'supportedLengthM': supported,
        'modelledShadedLengthM': shaded_length,
        'modelledShadedFraction': shaded_length / supported if shaded_length is not None else None,
        'unresolvedLengthM': mapped.length - (shaded_length or 0),
    }, shaded)


def analyse(paths, requested, supported, footprint_mask, shadow, shadow_reason, include_layers,
            intervention=None, combined=None):
    if len(paths) > MAX_PATHS:
        raise Unsupported('PEDESTRIAN_PATH_COUNT_LIMIT')
    for region in [requested, supported, footprint_mask]:
        prepare(region)
    if shadow is not None:
        shadow = area_shadow(shadow)
        prepare(shadow)
    groups = {'mapped': [], 'inside': [], 'eligible': []}
    layers = {key: [] for key in ('infrastructureLayer', 'shadedLayer', 'unresolvedLayer')}
    vertices = output_vertices = grade_excluded = 0
    for path in paths:
        original = shape(path['geometry'])
        vertices += get_num_coordinates(original)
        if vertices > MAX_VERTICES:
            raise Unsupported('PEDESTRIAN_PATH_COMPLEXITY_LIMIT')
        if (original.geom_type not in ('LineString', 'MultiLineString') or
                original.is_empty or original.has_z or not original.is_valid):
            raise Unsupported('INVALID_RETAINED_PEDESTRIAN_GEOMETRY')
        mapped = clip_lines(merged_lines([transform(FORWARD, original)]), requested)
        if mapped.is_empty:
            continue
        inside = clip_lines(mapped, supported)
        grade = path.get('gradeExclusion')
        eligible = MultiLineString() if grade else merged_lines([outside(inside, footprint_mask)])
        grade_excluded += bool(grade)
        groups['mapped'].append(mapped)
        groups['inside'].append(inside)
        groups['eligible'].append(eligible)
        if include_layers:
            metrics, shaded = measurements(mapped, inside, eligible, shadow, shadow_reason)
            props = {key: value for key, value in path.items() if key != 'geometry'}
            props.update(metrics)
            if grade and inside.length and shadow is not None:
                props['nullReason'] = grade
            identity = {'id': path['id'], 'sourceId': path['sourceId']}
            unresolved = mapped if shadow is None or grade else merged_lines([
                outside(mapped, supported), clip_lines(inside, footprint_mask), outside(eligible, shadow)])
            for key, geometry, properties in (
                ('infrastructureLayer', mapped, props), ('shadedLayer', shaded, identity),
                ('unresolvedLayer', unresolved, identity),
            ):
                if not geometry.is_empty:
                    output_vertices += get_num_coordinates(geometry)
                    if output_vertices > MAX_OUTPUT_VERTICES:
                        raise Unsupported('PEDESTRIAN_OUTPUT_COMPLEXITY_LIMIT')
                    layers[key].append(feature(geometry, properties))
    mapped, inside, eligible = (merged_lines(lines) for lines in groups.values())
    metrics, baseline_shaded = measurements(mapped, inside, eligible, shadow, shadow_reason)
    if intervention is not None:
        walking, combined_shaded = measurements(mapped, inside, eligible,
                                                area_shadow(combined) if combined is not None else None,
                                                intervention['nullReason'])
        additional = merged_lines([outside(combined_shaded, baseline_shaded)])
        if get_num_coordinates(additional) > MAX_OUTPUT_VERTICES:
            raise Unsupported('INTERVENTION_PEDESTRIAN_OUTPUT_COMPLEXITY_LIMIT')
        combined_length = walking['modelledShadedLengthM']
        intervention.update(
            baselineShadedLengthM=metrics['modelledShadedLengthM'],
            combinedShadedLengthM=combined_length,
            additionalShadedLengthM=additional.length if combined_length is not None else None,
            pedestrianNullReason=walking['nullReason'],
            supportedPedestrianLengthM=metrics['supportedLengthM'],
            unresolvedBaselineLengthM=metrics['unresolvedLengthM'],
            unresolvedCombinedLengthM=walking['unresolvedLengthM'] if combined_length is not None else None,
            additionalPedestrianLayer=fc([feature(additional, {})]) if not additional.is_empty else fc([]),
        )
    result = {
        **metrics, 'mappedSegmentCount': len(groups['mapped']),
        'gradeExcludedSegmentCount': grade_excluded,
    }
    if include_layers:
        result.update({key: fc(features) for key, features in layers.items()})
        result.update(
            algorithm={'id': 'PEDESTRIAN_SHADING', 'version': '1.0.0'},
            lengthCrs='EPSG:32640',
            fractionDenominator='SUPPORTED_MAPPED_PEDESTRIAN_LENGTH_M',
            inventoryCompleteness='UNKNOWN',
        )
    return result
