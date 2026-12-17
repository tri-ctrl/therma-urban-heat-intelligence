# ADR 0028 — Immutable scoped intervention proposals

Date: 2026-12-06. TH-020 engineering under ADR0019; original acceptance preserved.

Store proposal versions in the additive Flyway V10 `therma.scenario_version` table.
Each version binds the exact REAL AOI, component, mapped object, rule configuration
and trusted source profile. Recompute the selected candidate at save time; do not
accept client-supplied findings, approval or provenance. Original mapped geometry
remains baseline evidence. Proposed WGS84 polygons and editable parameters are user
assumptions, with explicit nulls rather than defaults. They are separate from
observations and from independently validated products. No SYNTHETIC fixture is
published as REAL scientific data. Actual acceptance proposals copy retained mapped
footprints; rejected synthetic invalid geometries are never stored.

Structural validation bounds coordinates and parameters. PostGIS checks topology,
positive projected EPSG:32640 area and containment inside the exact selected AOI.
Containment does not establish site feasibility. Supported input bounds limit the
software domain (height200m, crown100m, transmissivity0–1); they are not scientific
criteria. Scenario times require an explicit offset and are stored canonically UTC.
Costs remain assumptions; their amount/date/source can be independently unknown.

Versions use a project lock, unique predecessor and immutable insertion. A new
version retains the original scoped candidate; stale predecessors return409. Reads
and writes enforce project membership; reviewer writes are denied. Public data never
contains storage URLs. Source product maturity and release policy remain unchanged.

Saving is not execution. An explicit simulate request currently returns a structured
UNAVAILABLE result with no job and null shadow/temperature outputs. Suitable baseline
height/DSM geometry and forcing are missing; shadow implementation belongs to TH-021.
User-entered height or an existing observation time cannot establish those inputs.
No durable scientific job is manufactured for an unavailable calculation. The next
task must replace only the applicable implementation gap, preserving actual input
and release gates.

The production canvas reuses MapLibre with separately labelled baseline/proposal
overlays, coordinate drawing, undo/close, GeoJSON editing and accessible coordinates.
Blank parameters remain null; edits invalidate prior execution availability. Saving
and explicit running are distinct controls. The selected AOI/component persists
across question navigation. Synthetic demonstration remains a separate project mode.
