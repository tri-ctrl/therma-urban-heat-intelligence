# ADR 0017 — Retained OSM urban object catalogue

Date: 2026-12-05. Status: accepted implementation decision within TH-013 scope.

TH-013 depends only on completed TH-005 and TH-007. Its acceptance is stable IDs,
categories, geometry and provenance. It does not require TH-012 scientific approval
or authorize the TH-014 Spatial Context Engine. TH-012 stays BLOCKED. No additional
source acquisition, study-scope change or scientific threshold is introduced.

URBAN_OBJECTS 1.0.0 reuses an exact-project/exact-AOI published OSM context asset.
It hashes and reads at most 16 MiB / 20,000 features; each geometry has a 100,000
vertex quota. These are engineering resource quotas, not scientific thresholds.
Stable UUID v5 uses the standard URL namespace and canonical OSM type/ID URL;
source version, update timestamp, tags, asset/run IDs and hashes remain separate.
Duplicate identical records are counted once. The retained exporter also emits
615 closed ways as both LineString and MultiPolygon with identical tags. All 615
lines exactly equal the area boundaries. Only such same-tag boundary/area pairs
collapse to the original area geometry; duplicate representation counts remain
explicit. Other conflicting source IDs fail closed. No original byte is altered.
Invalid geometries are excluded with explicit counts; originals are never repaired.
Missing update timestamps remain null with a reason.

A catalogue includes valid original WGS84 geometries intersecting the exact approved
AOI. Complete crossing geometries are preserved. Distant/outside records present in
the retained extraction are explicitly excluded. This is topological selection,
not metric context buffers, clipped areas, path lengths or thermal association.

Tag rules permit multiple categories: BUILDING (building other than no), SCHOOL
(amenity=school), HOSPITAL (amenity/healthcare=hospital), BUS_STOP (highway=bus_stop,
or public_transport=platform/stop_position with bus=yes), PARK (leisure=park).
Line geometries with highway=footway/path/pedestrian/steps are PEDESTRIAN_PATH;
other highway-tagged lines are ROAD. Unmatched objects are OTHER. Tags and geometry
remain authoritative evidence; categories do not establish verified use or absence.
No canopy, height, occupancy, population or heat exposure is inferred.

Existing leased jobs, cancellation, retry and fencing remain in use. The compact
manifest references one immutable catalogue asset. The separate science API
reproduces the entire bounded catalogue from the original, verifies staged bytes,
and returns reproduced records in an algorithm-specific bounded verification
response (16 MiB; other algorithms retain 4 KiB). Java bulk inserts all objects
with assets, manifest, terminal state and event in its existing single publication
transaction. Additive Flyway V9 owns the new table and spatial/category indexes;
V1–V8 and all source/thermal/vegetation/hotspot records remain unchanged.

Scoped paginated APIs and an accessible selected-AOI catalogue expose identity,
categories, original geometry/tags and provenance. Catalogue summaries preserve
snapshot time, ODbL attribution, unknown completeness, historicalAlignment=false,
review PENDING and independent validation NOT_PERFORMED. Technical reproduction
is not independent scientific validation. Scientific gates remain unchanged.
