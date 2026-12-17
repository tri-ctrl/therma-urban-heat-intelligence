# ADR 0054 — Partial pedestrian shading on retained mapped lines

**Status** Accepted for local research engineering, 2026-12-16.

Use the retained authorized OSM catalogue for pedestrian infrastructure. Eligible
source line classes are the catalogue's `PEDESTRIAN_PATH` lines and explicitly
foot-designated shared cycleways. Road centrelines, crossing points, crossing
areas and construction features provide no pedestrian length. Source geometry,
stable catalogue/OSM IDs, class, version, timestamp and available attributes are
retained. Missing access, completeness and connectivity remain unknown.

Extend the existing scoped `/api/v1/gis/shadows` and private science endpoint.
Reuse the exact NREL SPA instant and BUILDING_SHADOW 1.0.0 metric projection,
caster eligibility, union and ground mask. Pass the metric receiver and shadow
geometry directly to PEDESTRIAN_SHADING 1.0.0 in the same Python calculation.
No second shadow model or WGS84 export/reprojection participates in the line
analysis. No persistence, migrations or new data services.

Measure planimetric EPSG:32640 length. Clip mapped lines to the requested
geography. Retain AOI line support separately. The fraction uses mapped,
AOI-supported, flat-reference ground length when the shadow calculation is
available. Exclude bridges, tunnels, covered or nonzero-layer lines and occupied
building footprint interiors and boundaries from flat-ground support. Valid modelled zero has a usable
denominator. Unsupported cases carry null shaded length/fraction and a reason.
Unresolved length is requested mapped length less modelled shaded length. Every
unresolved metre retains unknown shade conditions.

Union coincident line portions before geographic length measurement. Keep each
source ID for segment inspection. Segment results overlap where sources overlap.
Geometry is clipped/split for display, while the original remains available in
the shared inspector. Facility receivers use the existing 100, 300 and 500 m
EPSG:32640 facility buffers and authorized AOI. They describe only the retained
mapped context. The comparison samples 09:00, 12:00 and 15:00 local time on the
same date and geography, with no interpolation or duration calculation.

The endpoint remains read-only and RESEARCH only. Existing project/published
source authorization, private service authentication, request/concurrency limits
and REAL/SYNTHETIC isolation apply. Generated pedestrian map exports are
disabled. ODbL attribution and WorldPop export restrictions remain. Scientific
acceptance, operational inference and external release are separate.
