# ADR 0039 — Authorized GIS views and configured display sources

Date: 2026-12-06. TH-031 research engineering, owner GIS amendment.

Expose existing published PostGIS grids/components/objects through bounded MVT and
exact feature pages. Every request verifies membership, exact active AOI, successful
REAL publication and algorithm. Tile authorization reads only publication identity;
it does not repeatedly decode large scientific manifests. Tiles have a 2MiB/2,000
feature bound; dense urban rendering begins at zoom13. Hover highlights rendered
geometry locally with no backend calls. Numerical identification reads original
database fields, never raster colours. Lists and map share source/stable identity.

Use the existing metric context region SQL for requested versus AOI-clipped support.
Temporary queries never write AOIs. Bound inputs to256positions, supported0/100/300/
500m point radii,25km²/100km and within5km of the exact study. PostGIS EPSG:32640
provides local metric measurements and clips object queries to retained support.
This is geometric discovery, not a new scientific heat algorithm or effect estimate.

Additive V11 stores only project display configurations. Global administrator role
and project write membership are both required. Rights/attribution are mandatory.
No arbitrary fetch/proxy, credentials, remote style discovery or private-network URLs.
Inline MapLibre styles contain bounded raster/vector tile sources and compatible
layers. XYZ-compatible WMS/WMTS are visual context only. Explicit HTTPS host allowlist
defaults empty; existing same-origin CSP remains an independent external-network
gate. Local light/dark backgrounds provide a functional fallback. Do not invent
street/imagery sources or download/redistribute licensed tiles.

The five retained thermal timestamps are all2023. Only one had a COG display at
recovery. Additional dates may use the existing COG_PREPARE service on the exact
retained successful grids referenced by the published exploratory run. This is
necessary format/display preparation, not acquisition, ingestion, scientific
reprocessing or acceptance. Preserve original bytes/runs and verify unchanged
source pixels. Record new immutable display artifacts separately in preservation
evidence. Comparability stays DRAFT; no analytical difference product is authorized.

TH-012-E COMPLETED, S/parent BLOCKED, V NOT_PERFORMED; all original acquisition
reviews and scientific/operational release denials remain authoritative.
