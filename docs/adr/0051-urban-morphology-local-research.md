# ADR 0051 — Retained building morphology for local research

Date: 2026-12-15. Owner approved UM0–UM7 engineering only. This supersedes the
candidate's proposal-only stop, not any scientific or external-release gate.
No TH-033–046 definitions are created. Concept B and the single MapLibre map remain.

Use only valid positive-area BUILDING-tagged polygons in the exact published
URBAN_OBJECTS catalogue. A building-tagged point is context, not a footprint.
Stable catalogue UUIDs and OSM identities are preserved. Count distinct intersecting
footprints with positive clipped area; this is a mapped-record count, not independently
verified physical buildings. Polygon overlaps are unioned before reporting area or
built-up ratio. Count density uses mapped records per km² of authorized geographic
support, with inventory completeness UNKNOWN. Zero mapped records never proves absence.
Use EPSG:6933 areas, EPSG:32640 existing metric buffers, original geometry for selection,
and AOI-clipped geometry for analysis. No floor-area ratio or level-to-height conversion.

Reuse retained OSM height tags; no additional dataset is needed. Numeric unsuffixed
height is metres; accept explicit m and ft units with exact conversion. Height is
source-reported top above local ground, not geodetic elevation or verified measurement.
Unknown methods/accuracy/datum stay null. Explicit modelled-source tags are classified
separately. Missing/malformed height remains UNKNOWN, including levels-only buildings.
Keep building:levels separately without inferring metres. Extrude only positive valid
source heights with a supported base: explicit min_height, or local ground zero when
no elevated-base tag exists. A positive building:min_level without min_height is not
converted; disable its extrusion and disclose missing base. An invalid/conflicting
base also disables extrusion. Rendering uses a flat local-ground reference and is
not a terrain-correct model. Known height and extrusion availability are separate.

Extend existing GIS MVT and inspector APIs; PostGIS computes bounded summaries and
250 m equal-area display bins. Each density bin counts positive-area intersections;
records can cross bins, so bin counts are not additive. Clip edge bins to support.
Reuse accepted-cell LST/NDVI area summaries for the region and unioned footprints,
retaining independent dates, resolution, QA support and lineage. These are descriptive
co-occurrences, not causal or historically matched results. Existing population and
facility capabilities remain available; population export guards are unchanged.
Morphology endpoints permit local RESEARCH only. No new persistence, migration,
service, scientific run, release archive, shadow or cooling calculation.

Source semantics checked on 2026-12-15:
- https://wiki.openstreetmap.org/wiki/Key:height
- https://wiki.openstreetmap.org/wiki/Key:min_height
- https://wiki.openstreetmap.org/wiki/Key:building:levels
- https://www.openstreetmap.org/copyright (ODbL; attribution retained; external release not authorized).
