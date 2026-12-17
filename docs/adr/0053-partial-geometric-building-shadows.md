# ADR 0053 — Partial geometric building shadows

Date: 2026-12-16. Owner DYNAMIC SOLAR AND SHADOW SIMULATION approval authorizes
bounded local research engineering and experimental retained-building projection.
It supersedes the prepared-only stop in the next-candidate document for this scope.
SS0–SS6 are execution checkpoints, not new roadmap IDs. ADR0019 scientific and
release separation, ADR0044 Concept B and ADR0052 vegetation limitations remain.

Reuse ALG-0111.0.0 solar position: pinned pvlib0.13.1 NumPy NREL SPA, geometric
unrefracted elevation, azimuth clockwise from true north, assumed reference altitude
0m and calendar-model Delta-T. The study AOI point-on-surface is the disclosed
reference location; rays are parallel over this bounded study. Explicit IANA local
date/time converts to UTC; default Asia/Dubai,15minute increments,1900–2100domain.
Ambiguous/nonexistent civil times are rejected. Solar reference verification uses
two published NREL cases with0.0001degree absolute tolerance, allowing rounding
and unrefracted reference-altitude conventions; this tests software, not shadow
accuracy. References: [pvlib SPA API](https://pvlib-python.readthedocs.io/en/v0.13.1/reference/generated/pvlib.solarposition.spa_python.html)
and [published reference cases](https://github.com/pvlib/pvlib-python/blob/v0.13.1/tests/test_solarposition.py).

BUILDING_SHADOW1.0.0 is one authoritative Python path in the existing private
science API. Spring authorizes the exact active project/AOI and successful REAL
URBAN_OBJECTS publication before assembling retained geometry/heights. Public
clients supply receiver identity/geometry and time, never caster heights or
scientific attestations. No new service, migration, ingestion, background job,
intervention execution or source mutation. Existing scenario DSM execution gates
remain unchanged; this explicitly partial flat-prism experiment does not satisfy
DATA-HEIGHT-FORCING or imply availability of the legacy complete DSM products.

Independent casting eligibility requires a valid nonempty two-dimensional Polygon
or MultiPolygon and finite supported source top0<h<=1000m with0<=base<top. Existing
height/base parsers preserve source semantics; the extrudable flag is not consulted.
Levels are never converted. All available caster footprints retain their full
extent before clipping; selection changes only the receiver. Unknown heights and
unsupported bases have exclusion reasons and no inferred shadow contribution.
Source records/parts are counted, not independently verified physical buildings.

Coordinates use the retained EPSG32640 metric plane. At each object reference
point, a WGS84 geodesic1m step opposite the solar azimuth supplies local true-to-grid
orientation and projection scale. The top displacement is h/tan(elevation); sweep
starts at base/top times that displacement. Endpoint polygons plus quadrilaterals
from every exterior/interior ring edge form the exact planar footprint-segment sum.
This retains concavity, multipart support and surviving courtyard holes; no convex
hull replaces a general footprint. Roof shapes/transparency are not inferred.

Union projected prisms, subtract the union of all retained valid building footprints
as an assumed occupied ground mask, then clip to the exact authorized AOI and
requested receiver. The mask conservatively excludes ground beneath elevated-base
footprints too; accessibility is unknown. Geometry is validated and output is never
truncated. Metrics use EPSG6933 areas. The whole-AOI unioned ground shadow and the
requested/AOI-supported intersection are distinct fields. Fraction denominator is
AOI-supported requested area, including mapped footprints; footprint area is reported
separately. Zero is allowed for an actually computed empty geometric intersection;
unsupported, night, missing eligibility and outside-AOI results remain null.

Domain: solar elevation5–90degrees; lower elevation/night return explicit reasons.
No maximum shadow length is silently clamped: required length>10000m is unsupported.
At most2000building records,50000total footprint vertices,10000per object,
10000analysis vertices,100000output vertices,25km²requested receiver within5km of
AOI. Public JSON<=1MiB, private streamed JSON<=8MiB, response<=16MiB. Existing
request controls plus one active simulation per API/science process bound work.
Local directions use a linear projected approximation, not terrain-aware rays.

The model is PARTIAL/MODELLED/LOCAL RESEARCH. Inventory completeness, height accuracy,
vertical compatibility, terrain, trees/crowns and external occluders remain unknown
or unsupported. Report maximum required caster search distance without claiming
that an exterior inventory covers it. Absence of a modelled shadow never establishes
sunlit space. Current OSM geometry cannot reconstruct historical configurations.
No temperature, comfort, radiation, health, intervention, pedestrian or duration model.

Concept B reuses the single workspace, MapLibre, layer manager, shared inspector,
selection, camera and tokens. Simulation time remains separate from satellite
observation time. A300msdebounce coalesces changes; AbortController plus a full
request key clears obsolete geometry and rejects late responses. Playback advances
one15minute step only after the current response and a1.5spause, ends at23:45,
and stops on scope/date/zone/selection changes or workspace exit. Private bounded
work may finish after an HTTP client disconnects; no abandoned jobs/queues are
created. Derived map exports remain disabled while simulation layers are selected.

Preserve OSM/ODbL attribution, population redistribution/export restrictions,
TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability DRAFT. Engineering
fixtures and the bounded production smoke do not independently validate real-world
shadow accuracy or authorize external release.
