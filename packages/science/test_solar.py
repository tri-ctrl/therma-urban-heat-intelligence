"""Explicit synthetic geometry fixtures and published NREL solar reference."""
import numpy as np
import pytest
from solar import solar_position, shadow_mask, shade_hours, segment_shaded_fraction, ShadowUnavailable


def test_published_nrel_spa_fixture_and_offset_equivalence():
    # pvlib v0.13.1 tests/conftest.py and test_solarposition.py, NREL Golden fixture.
    p = solar_position('2003-10-17T12:30:30-07:00', 39.742476, -105.1786, 1830.14, 67)
    assert p['elevationDegrees'] == pytest.approx(39.872046, abs=0.00001)
    assert p['azimuthDegrees'] == pytest.approx(194.340241, abs=0.00001)
    assert p == solar_position('2003-10-17T19:30:30Z', 39.742476, -105.1786, 1830.14, 67)
    with pytest.raises(ValueError):
        solar_position('2003-10-17T12:30:30', 39, -105)


def test_known_wall_shadow_direction_length_union_and_metric_resolution():
    # Synthetic 3m wall, sun due east at45deg: two full cell centres west are shaded.
    dsm = np.zeros((9, 15)); dsm[:, 8] = 3
    mask, support = shadow_mask(dsm, 1, 90, 45)
    assert np.flatnonzero(mask[4]).tolist() == [6, 7]
    assert not mask[:, 9:].any()
    assert not support[:, -1].any()  # Missing surrounding context never becomes clear sky.
    shifted, _ = shadow_mask(dsm + 100, 1, 90, 45)
    assert np.array_equal(mask, shifted)  # Datum translation cannot change shadows.
    coarser, _ = shadow_mask(dsm, 2, 90, 45)
    assert np.flatnonzero(coarser[4]).tolist() == [7]
    dsm[:, 7] = 3
    union, _ = shadow_mask(dsm, 1, 90, 45)
    assert np.flatnonzero(union[4]).tolist() == [5, 6]  # Wall roofs are not double counted.
    north = np.zeros((15, 9)); north[5, :] = 3
    mask, _ = shadow_mask(north, 1, 0, 45)
    assert np.flatnonzero(mask[:, 4]).tolist() == [6, 7]


def test_missing_nodata_low_sun_night_and_resource_bounds():
    for dsm, angle, reason in [(None,45,'HEIGHT_DSM_UNAVAILABLE'), ([[0,float('nan')]],45,'DSM_NODATA'),
                              ([[0]],0,'SUN_BELOW_HORIZON'), ([[0]],4.99,'LOW_SUN'),
                              ([[0,1000]],5,'EXCEEDS_SUPPORTED_HALO')]:
        with pytest.raises(ShadowUnavailable, match=reason):
            shadow_mask(dsm, 1, 90, angle)
    with pytest.raises(ValueError):
        shadow_mask(np.zeros((257,1)), 1, 90, 45)
    with pytest.raises(ValueError):
        shadow_mask([[0]], 0, 90, 45)


def test_quarter_hour_aggregation_keeps_partial_support_and_missing_intervals():
    dsm = np.zeros((9,15)); dsm[:,8] = 3
    positions = [{'timeUtc': f'2023-09-24T06:{minute:02}:00Z', 'azimuthDegrees':90, 'elevationDegrees':45} for minute in (0,15,30)]
    r = shade_hours(dsm, 1, positions)
    assert r['hours'][4,7] == 0.75 and r['hours'][4,9] == 0
    assert r['missingIntervals'] == 0 and r['supported'][4,7]
    positions[1]['elevationDegrees'] = 1
    r = shade_hours(dsm, 1, positions)
    assert r['hours'][4,7] == 0.5 and r['missingIntervals'] == 1
    positions[0]['timeUtc'] = '2023-09-24T05:00:00Z'
    with pytest.raises(ValueError):
        shade_hours(dsm, 1, positions)


def test_segment_fraction_uses_metric_length_and_refuses_unsupported_context():
    dsm = np.zeros((9,15)); dsm[:,8] = 3
    mask, support = shadow_mask(dsm, 1, 90, 45)
    weights = np.zeros(dsm.shape); weights[4,7] = 2; weights[4,9] = 3
    assert segment_shaded_fraction(mask,support,weights) == {'value':0.4,'nullReason':None}
    weights[4,-1] = 1
    assert segment_shaded_fraction(mask,support,weights)['value'] is None
    assert segment_shaded_fraction(mask,support,np.zeros(dsm.shape))['nullReason'] == 'NO_MAPPED_SEGMENT_SUPPORT'
