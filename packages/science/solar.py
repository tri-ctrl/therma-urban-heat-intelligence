"""ALG-011 1.0.0: geometric solar position and bounded surface ray casting.

North-up square projected DSM tiles only. Callers must provide source/QA/units,
matching ground datum, sufficient surrounding context and optical assumptions.
This module does not establish those inputs or grant scientific acceptance.
"""
from datetime import datetime, timezone
import math
import numpy as np
import pandas as pd
import pvlib

VERSION = '1.0.0'
MIN_ELEVATION_DEG = 5.0  # Numerical domain, not a scientific acceptance threshold.
MAX_SIDE = 256
MAX_STEPS = 512


class ShadowUnavailable(ValueError):
    """Machine-readable reason; never substitute zero for unavailable shade."""


def solar_position(time_utc, latitude, longitude, altitude_m=0.0, delta_t=None):
    instant = datetime.fromisoformat(time_utc.replace('Z', '+00:00'))
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError('OFFSET_QUALIFIED_TIME_REQUIRED')
    if not (1900 <= instant.year <= 2100):
        raise ValueError('TIME_OUTSIDE_SUPPORTED_1900_2100_DOMAIN')
    if not all(math.isfinite(v) for v in (latitude, longitude, altitude_m)) or not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError('VALID_WGS84_LOCATION_REQUIRED')
    # Unrefracted elevation: pressure=0 disables refraction; temperature is unused.
    row = pvlib.solarposition.spa_python(pd.DatetimeIndex([instant]), latitude, longitude,
        altitude=altitude_m, pressure=0, temperature=0, delta_t=delta_t, how='numpy').iloc[0]
    elevation, azimuth = float(row.elevation), float(row.azimuth)
    return {'timeUtc': instant.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'latitude': latitude, 'longitude': longitude, 'elevationDegrees': elevation,
        'azimuthDegrees': azimuth, 'evidenceClass': 'MODELLED', 'algorithmVersion': VERSION,
        'library': 'pvlib ' + pvlib.__version__,
        'status': 'NIGHT' if elevation <= 0 else 'LOW_SUN' if elevation < MIN_ELEVATION_DEG else 'AVAILABLE',
        'assumptions': ['Geometric unrefracted NREL SPA; azimuth clockwise from north',
            'Scenario time is a user assumption; position is not weather or irradiance',
            'Reference altitude (m): ' + str(altitude_m),
            'Delta-T uses pvlib calendar model' if delta_t is None else 'Explicit Delta-T fixture parameter']}


def shadow_mask(dsm_m, resolution_m, azimuth_degrees, elevation_degrees):
    """Return opaque surface occlusion plus explicit context-support mask.

    O(512 * tile cells) work and O(tile cells) memory; no full-scene arrays or
    implicit padding with zero heights. Unknown/outside support stays unavailable.
    The result describes geometric surface occlusion, not radiation or cooling.
    """
    if dsm_m is None:
        raise ShadowUnavailable('HEIGHT_DSM_UNAVAILABLE')
    if not all(math.isfinite(v) for v in (resolution_m, azimuth_degrees, elevation_degrees)) or resolution_m <= 0 or not 0 <= azimuth_degrees < 360 or not -90 <= elevation_degrees <= 90:
        raise ValueError('INVALID_METRIC_GRID_OR_SOLAR_GEOMETRY')
    if elevation_degrees <= 0:
        raise ShadowUnavailable('SUN_BELOW_HORIZON')
    if elevation_degrees < MIN_ELEVATION_DEG:
        raise ShadowUnavailable('LOW_SUN_OUTSIDE_RAY_CAST_DOMAIN')
    dsm = np.asarray(dsm_m, dtype=np.float64)
    if dsm.ndim != 2 or min(dsm.shape) < 1 or max(dsm.shape) > MAX_SIDE:
        raise ValueError('BOUNDED_DSM_TILE_REQUIRED')
    if not np.isfinite(dsm).all():
        raise ShadowUnavailable('DSM_NODATA_REQUIRES_VALID_CONTEXT')
    slope = math.tan(math.radians(elevation_degrees))
    steps = int(math.ceil(float(np.ptp(dsm)) / (resolution_m * slope)))
    if steps > MAX_STEPS:
        raise ShadowUnavailable('SHADOW_CONTEXT_EXCEEDS_SUPPORTED_HALO')
    shade = np.zeros(dsm.shape, dtype=bool)
    supported = np.ones(dsm.shape, dtype=bool)
    north, east = math.cos(math.radians(azimuth_degrees)), math.sin(math.radians(azimuth_degrees))
    seen = set()
    rows, cols = np.indices(dsm.shape)
    for step in range(1, steps + 1):
        dy, dx = -round(step * north), round(step * east)
        if (dy, dx) == (0, 0) or (dy, dx) in seen:
            continue
        seen.add((dy, dx))
        inside = (rows + dy >= 0) & (rows + dy < dsm.shape[0]) & (cols + dx >= 0) & (cols + dx < dsm.shape[1])
        supported &= inside
        r, c = np.nonzero(inside)
        distance = math.hypot(dy, dx) * resolution_m
        shade[r, c] |= dsm[r + dy, c + dx] > dsm[r, c] + distance * slope + 1e-9
    return shade, supported


def shade_hours(dsm_m, resolution_m, positions):
    """15-minute, start-of-interval geometry quadrature, at most one day.

    Each position represents one full interval. Night/low-sun gaps are explicit;
    returned hours are partial geometric hours and cannot be called daily totals.
    """
    if not 1 <= len(positions) <= 96:
        raise ValueError('ONE_TO_96_QUARTER_HOUR_INTERVALS_REQUIRED')
    times = [datetime.fromisoformat(p['timeUtc'].replace('Z', '+00:00')) for p in positions]
    if any(t.tzinfo is None for t in times) or any((b-a).total_seconds() != 900 for a,b in zip(times,times[1:])):
        raise ValueError('CONTIGUOUS_OFFSET_QUALIFIED_15_MINUTE_INTERVALS_REQUIRED')
    total = None
    support = None
    missing = []
    for p in positions:
        try:
            mask, valid = shadow_mask(dsm_m, resolution_m, p['azimuthDegrees'], p['elevationDegrees'])
        except ShadowUnavailable as ex:
            missing.append(str(ex)); continue
        if total is None:
            total = np.zeros(mask.shape, dtype=np.float64); support = valid.copy()
        total += mask * 0.25
        support &= valid
    if total is not None:
        total[~support] = np.nan  # Explicit internal nodata; JSON boundaries must emit null.
    return {'hours': total, 'supported': support, 'missingIntervals': len(missing),
        'missingReasons': sorted(set(missing)), 'intervalMinutes': 15, 'algorithmVersion': VERSION}


def segment_shaded_fraction(mask, supported, intersection_lengths_m):
    """Length-weighted segment indicator; raster weights must use metric clipping."""
    weights = np.asarray(intersection_lengths_m, dtype=np.float64)
    if weights.shape != mask.shape or supported.shape != mask.shape or not np.isfinite(weights).all() or (weights < 0).any():
        raise ValueError('FINITE_NONNEGATIVE_MATCHED_SEGMENT_WEIGHTS_REQUIRED')
    if weights.sum() == 0:
        return {'value': None, 'nullReason': 'NO_MAPPED_SEGMENT_SUPPORT'}
    if np.any((weights > 0) & ~supported):
        return {'value': None, 'nullReason': 'SEGMENT_SHADOW_CONTEXT_INCOMPLETE'}
    return {'value': float(weights[mask].sum() / weights.sum()), 'nullReason': None}
