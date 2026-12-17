# ADR 0029 — Geometric solar position and input-gated shadows

Date: 2026-12-06. TH-021 research engineering under ADR0019.

ALG-011 v1.0.0 uses pinned pvlib0.13.1 NREL SPA (NumPy, no GPU). The explicit
scenario run uses the immutable proposal's PostGIS point-on-surface location and
canonical assumed UTC time. Solar output is MODELLED geometric unrefracted position,
with clockwise-from-north azimuth, degree units and complete numerical assumptions.
Zero reference altitude and disabled atmospheric refraction are explicit geometric
conventions, never measured elevation, weather or default scientific observations.
Missing time produces null and SCENARIO_TIME_UNAVAILABLE. Service failures return
a retryable503; input time outside the supported1900–2100 software domain returns422.

Bounded north-up metric square DSM tiles support opaque surface ray casting,
union occlusion and15-minute geometric shade-hour quadrature. At most256x256cells,
512ray offsets and96time intervals are supported. Context support stays explicit;
there is no zero-height padding. Missing DSM/nodata, sun below horizon, elevation
below5degrees and excessive required context return machine-readable unavailable
reasons. The5degree limit is a software domain bound, not scientific QA policy.
Length-weighted segment fractions require supplied metric segment intersections
and complete context. Shadow masks describe geometry, never thermal response.
Nonopaque/seasonal canopy radiation and comfort remain unavailable.

Current retained inputs contain no suitable reviewed height/DSM/optical/forcing
package. Therefore no real shadow job is queued or fabricated; all real shadow and
shade-hour values remain null. User assumptions and source timestamps cannot satisfy
the DATA-HEIGHT-FORCING gate. The core's published solar reference and explicitly
synthetic DSM tests verify software only. Actual future execution must verify source
QA, units, datum, resolution, dates, context halo, licence and paired forcing, and
integrate with existing durable fenced execution before publishing any model result.

Original trusted profile/product provenance remains attached to the response.
Release checks run before private solar computation. TH012 science/review/validation
and release gates remain unchanged; no new imagery acquisition is authorized.

Primary references: [pvlib SPA API](https://pvlib-python.readthedocs.io/en/v0.13.1/reference/generated/pvlib.solarposition.spa_python.html),
[published NREL fixture configuration](https://github.com/pvlib/pvlib-python/blob/v0.13.1/tests/conftest.py)
and [fixture execution](https://github.com/pvlib/pvlib-python/blob/v0.13.1/tests/test_solarposition.py).
