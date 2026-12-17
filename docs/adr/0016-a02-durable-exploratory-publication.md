# ADR 0016 — Durable exploratory A02 spatial publication

Date: 2026-12-05. Scope: the approved A02 urban-relative alternative only.

Use the existing Java-owned durable lease protocol for HOTSPOT_PERSISTENCE 1.0.0.
The request explicitly selects URBAN_RELATIVE and 1–20 published LST source runs
for the exact approved REAL project/AOI. Canonically sorted run IDs make request
idempotency independent of input order. Conflicting payloads return 409. Matched
reference requests fail closed: neither a caller-supplied approval ID nor historical
WorldCover context can authorize matched-reference SUHI.

Snapshot source run IDs, published manifest and grid hashes, scene/sensor/time,
original thermal/QA/metadata hashes, exact AOI and reference kind. Reuse existing
checksum-verified grid JSON; do not reacquire imagery or rerun A01. The fixed
reference uses full accepted cells from the first chronological observation and
per-scene medians, matching the persisted preview. All numerical defaults remain
A02/ADR0015: 3 K, five unique dates per cell, 0.6 persistence, 30 reference cells,
70% area, eight neighbours, minimum three cells, date-block bootstrap 200/seed42.
No new scientific threshold or matching assumption is introduced.

Retain explicit nulls, counts, negative/zero anomalies, IQR and date-block intervals.
Polygonize components from exact metric grid cells using a union, without geometry
simplification (zero displacement). Eight-neighbour connectivity may produce a
MultiPolygon meeting at a point. Stable component IDs hash sorted member cell IDs.
The API transforms stored EPSG:32640 geometries to EPSG:4326; metric areas stay in m².

The worker stores an immutable result plus attempt-scoped manifest. The separate
science API verifies stored bytes, reloads source grids and reproduces all spatial
metrics, membership, geometry, coverage and limitations before publication.
This is technical verification, not independent scientific validation. Java checks
the lease again after verification. V8 adds separate hotspot cell/component tables;
source cells and vegetation tables are never updated. Asset catalogue registration,
all cells/components, the verified manifest, terminal job state and event share the
existing `JobController.publish` transaction. Any exception rolls back the entire
publication. Attempt fencing/primary keys prevent duplicate publication. Transient
failure uses the existing bounded three-attempt retry; cancellation/expiry cannot
publish. Private unregistered objects may remain after failure for recovery.

Canonical scoped API: POST `/analysis/hotspots/runs`, GET `/hotspots/layers`,
`/hotspots/cells` and `/hotspots`. Lists include only SUCCEEDED runs. Local previews
remain UNPUBLISHED_FOUNDATION and cannot appear through these routes. Frontend
labels every available result EXPLORATORY, displays valid counts/area, dates,
missing reasons and evidence, and preserves selected AOI through existing navigation.

The real publication is descriptive **urban-relative** persistence from five sampled
2023 dates. Comparability is PARTIAL. Weather, elevation, coastal and contemporary
land-cover matching remain NOT_ESTABLISHED; matched reference NOT_APPROVED.
Operational inference is disabled. Five observations do not demonstrate long-term
climatological persistence. Review remains PENDING and independent validation
NOT_PERFORMED. The roadmap's real comparable-scene acceptance cannot be silently
upgraded from technical sensor/season/hour eligibility: unresolved scientific
comparability must remain a stated acceptance gap. Engineering tests alone do not
close that gate.
