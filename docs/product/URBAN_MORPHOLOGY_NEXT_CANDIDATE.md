# Descriptive urban morphology — owner-approved engineering extension

The owner approved the prepared candidate on 2026-12-15 as UM0–UM7 execution
checkpoints, without new roadmap task IDs, scientific validation or external release.
See [engineering evidence](../validation/URBAN_MORPHOLOGY_2026-12-15.md),
[data completeness](../validation/URBAN_MORPHOLOGY_DATA_COMPLETENESS_2026-12-15.md)
and [ADR0051](../adr/0051-urban-morphology-local-research.md).

Implemented scope uses retained valid building polygons, explicit source heights,
shared authorized geographic support, the existing Concept B map/inspector and
descriptive LST/NDVI context. Mapped counts do not establish physical inventory
completeness; footprint coverage is unioned, with explicit clipping/denominators.
Park/path calculations remain available in the original context services and were
not reimplemented. No new data/service/migration or level-to-height conversion.

The next proposed feature is [vegetation/canopy intelligence](VEGETATION_CANOPY_NEXT_CANDIDATE.md).
[Shadow prerequisites](URBAN_MORPHOLOGY_SHADOW_FOUNDATION.md) remain a foundation
only; no simulation or cooling model is implemented. Stop after morphology;
future feature execution requires a new owner request.
