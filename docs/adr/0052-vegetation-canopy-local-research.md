# ADR 0052 — Descriptive vegetation profiles with explicit canopy gaps

Date: 2026-12-16. Owner-approved local engineering extension; VC0–VC7 are execution
checkpoints only. No new roadmap IDs or scientific/release authority.

Reuse retained publications, exact study authorization, Spring/PostGIS, existing
science population allocation and the Concept B React/MapLibre workspace. No new
service, migration, dataset processing or storage. VEGETATION_PROFILE 1.0.0 uses
EPSG:6933 unioned polygon intersections and existing EPSG:32640 context buffers.
A bounded polygon or existing object/hotspot context is clipped to the immutable AOI.
Overlapping polygons never add mapped coverage twice; source records remain unchanged.

Mapped vegetation is the union of polygons explicitly tagged natural wood, scrub,
grassland, heath, or landuse forest, grass, meadow, orchard, vineyard, plant_nursery.
It describes retained tags, with inventory completeness UNKNOWN. A valid mapped
zero is not observed absence. Park/garden/recreation-ground context is separate;
parks may include pavement and overlap tagged vegetation. Never add their areas.
Actual total vegetation, tree counts, canopy fraction, crown extent and vegetation
height stay null with reasons. No suitable retained tree/canopy/height data exists.

NDVI remains an observed spectral index. WorldCover2021 stays modelled historical
context; classes10/20/30/40/90/95/100 define historical vegetation classes, excluding
bare/sparse60. Geographic class estimates weight published accepted100m cell
compositions by clipped equal-area support; within-cell mixture is assumed and no
10m class position is reconstructed. Valid classified support is the sum of class
areas; missing/unaccepted cells are unknown. Source summaries retain native10m
sampling, original UTM algorithm, QA, dates, licences and hashes. New geographic
estimates are a distinct algorithm and do not overwrite original area summaries.

Single-date LST/NDVI summaries and joint accepted-cell footprints are descriptive.
Their within-cell native QA geography is unavailable. No temporal change, causal
cooling, personal risk, health vulnerability, arbitrary score or planting suitability.
Screening uses user-visible editable thresholds, AND logic, existing100m cells and
null-required-indicator exclusion. Population comes from existing allocation1.1.0
valid-support thermal-cell contributions; no new population model or sum across
overlapping facility buffers. Missing thermal/population support cannot become zero.

The sole optional source investigation was ETH Global Canopy Height2020. Its official
index includes N24E054 around this AOI; it is a10m modelled2020height product under
CC BY4.0, not individual crowns or local observed heights. Actual valid pixels,
per-pixel acquisition time, urban accuracy and suitable crown geometry were not
verified. No acquisition/publication or new model is justified for this bounded
vegetation engineering; retain null canopy/height and continue independently.
See the data evidence report for official links and retained index metadata.

Facility comparisons reuse exactly the same vegetation definitions and clipped
supports. All derived analysis is local RESEARCH only. Generated map/print exports
are disabled in the vegetation view and when its analytical overlays remain visible.
Existing backend source, population, scientific and export restrictions apply.
TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability DRAFT. No independent
validation or external release, shadow implementation, commit or publication.
