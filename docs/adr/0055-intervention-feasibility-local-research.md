# ADR 0055 · Local intervention feasibility screening

Decision date 2026-12-16. The owner authorized the prepared intervention
feasibility extension for local research. The IF checkpoints record execution
against existing TH-013, TH-014, TH-017, TH-020, TH-021, TH-031 and TH-032 evidence.

## Footprints and versions

Shade structures, tree planting and cool surfaces share the existing polygon
editor, map drawing, proposal catalogue and immutable scenario versions. A
retained pedestrian line can seed a footprint using an explicit 1–30 m full
width in EPSG:32640, flat ends and four buffer segments per quarter-circle.
The editor receives the resulting polygon in WGS84. It preserves the origin
catalogue, segment ID and assumed width through later edits. The width describes
the proposed footprint. The mapped centre line provides no measured path width.
Complex segment buffers that cannot be represented as a bounded single polygon
require a manually drawn footprint.

A new proposal retains its exact AOI and selected descriptive publications.
A version retains its parent scope, intervention type and segment origin, if
present. An authorized writer can save a newer version from the latest parent.
The server continues to serialize writes and reject stale predecessors. It
records author, time, footprint and compact screening evidence in the existing
scenario table. No schema migration or data acquisition is required.

## Spatial evidence

One PostGIS calculation handles preview and saved evidence. It validates bounded
closed WGS84 polygons, measures area and length in EPSG:32640, and clips
constraint intersections to the authorized AOI. The API reports outside area and
coverage. Only footprints entirely covered by the approved boundary can be
saved. Mapped polygon contacts require positive area, line contacts require
positive length, and covered mapped points are recorded as intersections.
Lengths and areas union overlaps within a constraint. Feature counts describe
distinct retained records and should not be summed across categories.

| Retained spatial support | Shade structure | Tree planting | Cool surface |
| --- | --- | --- | --- |
| Approved study boundary | Screen | Screen | Screen |
| Mapped building footprint and water or wetland polygon | Screen | Screen | Screen |
| Mapped vegetation polygon, tagged tree or tree row | Site-review context | Screen | Screen |
| Mapped road geometry | Screen | Screen | Site-review context |
| Mapped rail and supported utility inventory tags | Screen | Screen | Screen |

Mapped conflicts indicate a spatial intersection that calls for site review.
A no-conflict result applies to the retained records and tested geometry
dimension. Missing publications, missing applicable inventory or out-of-study
support leave the result insufficient. Site-review context can show an overlap
without applying a conflict rule. Land ownership, rights of way, underground
utilities, regulatory approval, engineering feasibility, accessibility and
topography lack supported site evidence. Road and utility lines carry no
inferred clearance envelope. ESA WorldCover 2021 shares stay descriptive
because the published cell mixtures do not locate water or vegetation within
each analysis cell.

The API bounds footprint positions, area and geographic vicinity, the retained
catalogue size and display geometry. A capped map preview leaves measurement
totals intact and discloses omitted intersections. Evidence includes source
manifest hash, run identity, inventory snapshot, attribution, intervention rule
version and the approved AOI version. Source maps remain historically dated and
incomplete.

## Context and release

The Act workspace displays 100 m nearby mapped pedestrian and facility context.
Footprint context calls the existing vegetation, observed LST and NDVI,
building morphology, estimated residential population and selected-time
pedestrian shading services. Each source retains its own date, coverage, QA and
provenance. Unresolved baseline shade remains unknown. Population has no
occupancy interpretation and its redistribution and generated export guards
still apply. Candidate versions, screening and generated candidate map views
are available for local research. Scientific and operational release remain
denied. TH-012-E is COMPLETED, TH-012-S BLOCKED, TH-012-V NOT_PERFORMED and
comparability DRAFT. The intervention-simulation candidate remains preparation
only.
