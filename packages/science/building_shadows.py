"""BUILDING_SHADOW 1.0.0: bounded opaque vertical-prism experiment on a flat plane.

Geometric research only. Incomplete inventory and absent shadows never prove sunlit
space. Full retained footprints cast before requested-region clipping. No terrain,
canopy, thermal, radiation, duration, intervention or pedestrian model is provided.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import math
from pyproj import Transformer, Geod
from shapely.geometry import shape, mapping, Polygon, MultiPolygon, GeometryCollection
from shapely.affinity import translate
from shapely.ops import transform, unary_union
from shapely import get_num_coordinates
from solar import solar_position, MIN_ELEVATION_DEG

VERSION = '1.0.0'
MAX_OBJECTS = 2000
MAX_VERTICES = 50000
MAX_LENGTH_M = 10000
GEOD = Geod(ellps='WGS84')
FORWARD = Transformer.from_crs(4326, 32640, always_xy=True).transform
INVERSE = Transformer.from_crs(32640, 4326, always_xy=True).transform
AREA = Transformer.from_crs(32640, 6933, always_xy=True).transform


class Unsupported(ValueError):
    """Explicit computational/geometric bound; never return a truncated result."""


def local_instant(date, time, zone):
    """Reject ambiguous/nonexistent civil times rather than guessing a UTC instant."""
    try:
        naive = datetime.strptime(date + 'T' + time, '%Y-%m-%dT%H:%M')
        if naive.strftime('%Y-%m-%dT%H:%M') != date + 'T' + time or naive.minute % 15:
            raise ValueError('QUARTER_HOUR_LOCAL_TIME_REQUIRED')
        tz = ZoneInfo(zone)
        candidates = {naive.replace(tzinfo=tz, fold=f).astimezone(timezone.utc)
                      for f in (0, 1)
                      if naive.replace(tzinfo=tz, fold=f).astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None) == naive}
        if len(candidates) != 1:
            raise ValueError('AMBIGUOUS_OR_NONEXISTENT_LOCAL_TIME')
        instant = candidates.pop()
        if not 1900 <= instant.year <= 2100:
            raise ValueError('TIME_OUTSIDE_SUPPORTED_1900_2100_DOMAIN')
        return instant.isoformat().replace('+00:00', 'Z')
    except ZoneInfoNotFoundError as ex:
        raise ValueError('EXPLICIT_IANA_TIMEZONE_REQUIRED') from ex


def polygon(value):
    g = shape(value)
    if not isinstance(g, (Polygon, MultiPolygon)) or g.is_empty or not g.is_valid:
        raise Unsupported('VALID_POLYGON_OR_MULTIPOLYGON_REQUIRED')
    if g.has_z or not all(math.isfinite(n) for n in g.bounds):
        raise Unsupported('FINITE_2D_GEOMETRY_REQUIRED')
    return g


def eligible(obj, g):
    """Independent casting criteria; rendering/extrudable flags are never consulted."""
    h, b = obj.get('heightM'), obj.get('baseM')
    if h is None:
        return 'HEIGHT_UNKNOWN'
    if not isinstance(h, (int, float)) or not math.isfinite(h) or not 0 < h <= 1000:
        return 'UNSUPPORTED_TOP_HEIGHT'
    if b is None or not isinstance(b, (int, float)) or not math.isfinite(b) or not 0 <= b < h:
        return 'SUPPORTED_EXPLICIT_BASE_REQUIRED'
    if g is None:
        return 'UNSUPPORTED_FOOTPRINT_GEOMETRY'
    return None


def swept(g, dx, dy, start=0):
    """Exact planar segment Minkowski sum via endpoint faces and every ring edge.

    Include interior ring edges: a courtyard survives precisely where every
    translated footprint leaves it open. A convex hull would erase concavities.
    """
    if isinstance(g, MultiPolygon):
        return unary_union([swept(p, dx, dy, start) for p in g.geoms])
    pieces = [translate(g, xoff=dx*start, yoff=dy*start), translate(g, xoff=dx, yoff=dy)]
    for ring in [g.exterior, *g.interiors]:
        for a, b in zip(ring.coords, list(ring.coords)[1:]):
            face = Polygon([(a[0]+dx*start,a[1]+dy*start), (b[0]+dx*start,b[1]+dy*start),
                            (b[0]+dx,b[1]+dy), (a[0]+dx,a[1]+dy)])
            if face.area > 1e-12:
                pieces.append(face)
    result = unary_union(pieces)
    if not result.is_valid:
        raise Unsupported('PROJECTED_GEOMETRY_INVALID')
    return result


def direction(lon, lat, azimuth, length):
    # One true-geodesic metre provides the local linear projected vector, including
    # UTM meridian convergence and scale. Shadow azimuth is opposite the sun.
    x, y = FORWARD(lon, lat)
    lon2, lat2, _ = GEOD.fwd(lon, lat, (azimuth+180) % 360, 1)
    x2, y2 = FORWARD(lon2, lat2)
    return (x2-x)*length, (y2-y)*length


def fc(features):
    return {'type':'FeatureCollection', 'features':features}


def feature(g, properties):
    return {'type':'Feature', 'geometry':mapping(transform(INVERSE,g)), 'properties':properties}


def calculate(request, receiver_analysis=None, intervention_analysis=None):
    aoi, requested = polygon(request['aoi']), polygon(request['requested'])
    # This retained UAE implementation uses the existing study's metric CRS only.
    bounds = unary_union([aoi,requested]).bounds
    if not (54 <= bounds[0] <= bounds[2] <= 60 and 0 <= bounds[1] <= bounds[3] <= 84):
        raise Unsupported('OUTSIDE_SUPPORTED_UTM_ZONE_40N')
    if get_num_coordinates(aoi)+get_num_coordinates(requested)>10000:
        raise Unsupported('ANALYSIS_GEOMETRY_COMPLEXITY_LIMIT')
    aoi, requested = transform(FORWARD,aoi), transform(FORWARD,requested)
    area = lambda g: float(transform(AREA,g).area)
    if not 0 < area(requested) <= 25000000 or not aoi.buffer(5000).covers(requested):
        raise Unsupported('ANALYSIS_REQUIRES_AT_MOST_25KM2_WITHIN_5KM_OF_AOI')
    supported = aoi if requested.covers(aoi) else requested.intersection(aoi)
    point = transform(INVERSE,aoi).representative_point()
    instant = local_instant(request['date'],request['localTime'],request['timezone'])
    solar = solar_position(instant,point.y,point.x)
    solar['daylightAvailable'] = solar['elevationDegrees'] > 0
    objects = request['objects']
    if len(objects)>MAX_OBJECTS:
        raise Unsupported('OBJECT_COUNT_LIMIT_2000')
    all_polygons, casters, features, excluded = [], [], [], []
    vertices=0
    for obj in objects:
        try:
            original=polygon(obj['geometry'])
            if not (54 <= original.bounds[0] <= original.bounds[2] <= 60 and 0 <= original.bounds[1] <= original.bounds[3] <= 84):
                raise Unsupported('CASTER_OUTSIDE_SUPPORTED_CRS')
            vertices += get_num_coordinates(original)
            if vertices>MAX_VERTICES or get_num_coordinates(original)>10000:
                raise Unsupported('FOOTPRINT_COMPLEXITY_LIMIT')
            g=transform(FORWARD,original)
            all_polygons.append(g)
        except (ValueError, TypeError, KeyError) as ex:
            if str(ex) in ['FOOTPRINT_COMPLEXITY_LIMIT','CASTER_OUTSIDE_SUPPORTED_CRS']:
                raise
            original=g=None
        reason=eligible(obj,g)
        properties={k:obj.get(k) for k in ['id','sourceId','heightM','baseM','heightClass','heightNullReason','heightSource']}
        properties.update(eligible=reason is None,exclusionReason=reason,kind='urban',runId=request['catalogueRunId'])
        if g is not None:
            features.append(feature(g,properties))
        if reason:
            excluded.append({'id':obj['id'],'reason':reason})
        else:
            casters.append((obj,g,original.representative_point()))
    inventory=unary_union(all_polygons)
    result={'algorithm':{'id':'BUILDING_SHADOW','version':VERSION},'solar':solar,
        'simulation':{'date':request['date'],'localTime':request['localTime'],'timezone':request['timezone'],'timeUtc':instant,'stepMinutes':15},
        'projectionCrs':'EPSG:32640','areaCrs':'EPSG:6933',
        'requestedAreaM2':area(requested),'supportedAreaM2':area(supported),
        'requestedGeometry':mapping(transform(INVERSE,requested)),
        'supportedGeometry':mapping(transform(INVERSE,supported)) if not supported.is_empty else None,
        'eligibleObjectCount':len(casters),'excludedObjectCount':len(excluded),
        'unknownHeightCount':sum(o.get('heightM') is None for o in objects if o.get('geometry',{}).get('type') in ['Polygon','MultiPolygon']),
        'excludedObjects':excluded,'buildingLayer':fc(features),'inventoryCompleteness':'UNKNOWN',
        'buildingFootprintAreaM2':area(inventory.intersection(supported)),
        'shadowLayer':fc([]),'modelledUnionedShadowAreaM2':None,'modelledShadowIntersectionAreaM2':None,
        'modelledShadowAreaFraction':None,'maximumShadowLengthM':None,
        'fractionDenominator':'AOI_SUPPORTED_REQUESTED_AREA_M2',
        'classification':'MODELLED','support':'PARTIAL','independentValidation':'NOT_PERFORMED'}
    def finish(shadow=None):
        if intervention_analysis is not None:
            intervention, combined = intervention_analysis(aoi, supported, inventory, shadow, result['nullReason'], solar, area)
            result['intervention'] = intervention
            if receiver_analysis is not None:
                result['pedestrian'] = receiver_analysis(requested, supported, inventory, shadow, result['nullReason'],
                                                         intervention=intervention, combined=combined)
        elif receiver_analysis is not None:
            result['pedestrian'] = receiver_analysis(requested, supported, inventory, shadow, result['nullReason'])
        return result

    reason = ('SUN_BELOW_HORIZON' if solar['elevationDegrees']<=0 else
              'LOW_SUN_BELOW_5_DEGREES' if solar['elevationDegrees']<MIN_ELEVATION_DEG else
              'OUTSIDE_AUTHORIZED_AOI' if supported.is_empty or supported.area<=0 else
              'NO_ELIGIBLE_CASTERS_IN_INCOMPLETE_INVENTORY' if not casters else None)
    if reason:
        result.update(status='UNSUPPORTED',nullReason=reason)
        return finish()
    tangent=math.tan(math.radians(solar['elevationDegrees']))
    lengths=[o['heightM']/tangent for o,_,_ in casters]
    result['maximumShadowLengthM']=max(lengths)
    if max(lengths)>MAX_LENGTH_M:
        result.update(status='UNSUPPORTED',nullReason='REQUIRED_SHADOW_LENGTH_EXCEEDS_10000M_NO_TRUNCATION')
        return finish()
    projections=[]
    for (obj,g,p),length in zip(casters,lengths):
        dx,dy=direction(p.x,p.y,solar['azimuthDegrees'],length)
        projections.append(swept(g,dx,dy,obj['baseM']/obj['heightM']))
    # Union FIRST; all mapped footprints excluded from assumed ground receiver.
    ground=unary_union(projections).difference(inventory).intersection(aoi)
    intersection=ground if supported.equals(aoi) else ground.intersection(supported)
    if not ground.is_valid or not intersection.is_valid:
        raise Unsupported('UNION_OR_CLIPPED_GEOMETRY_INVALID')
    if get_num_coordinates(intersection)>100000:
        raise Unsupported('OUTPUT_GEOMETRY_COMPLEXITY_LIMIT_NO_TRUNCATION')
    result.update(status='PARTIAL',nullReason=None,modelledUnionedShadowAreaM2=area(ground),
                  modelledShadowIntersectionAreaM2=area(intersection),modelledShadowAreaFraction=area(intersection)/area(supported),
                  shadowLayer=fc([feature(intersection,{'label':'Modelled shadow from supported buildings'})]) if intersection.area>0 else fc([]))
    return finish(intersection)
