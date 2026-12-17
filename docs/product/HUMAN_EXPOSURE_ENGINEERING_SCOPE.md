# Human exposure engineering slice — owner-approved TH-017 extension

2026-12-12. Owner approved this existing F0–F7 scope for local research engineering.
Original TH-017 acceptance is preserved; no new roadmap IDs. [ADR0049](../adr/0049-human-exposure-local-research-extension.md)
records local source rights and redistribution restrictions. Engineering approval does
not establish scientific approval, independent validation or release permission.

| Checkpoint | Implementation and required evidence |
| --- | --- |
| F0 | Recover original tasks, typed phase edges and scientific restrictions; resolve absent future task definitions without inventing dependencies. |
| F1 | One provider: provisionally WorldPop UAE 2020, catalogue 6514. Retain official metadata, exact version/URL, retrieval time, bytes/SHA256, semantics, reference year, CRS/transform, native support, NoData and licence applicability. No provider-published digest has been obtained. |
| F2 | Extend existing allowlisted acquisition route, Python worker, fenced leases/heartbeat/cancellation/idempotency, checksum-addressed storage, science-API reproduction and atomic publication. Bound bytes/time/retries/window size; preserve HTTPS verification. Require exact authorized REAL project/approved AOI. Retain native originals; add population assets only. Assess existing publication tables before adding a genuinely required additive migration; never edit applied V1–V11. No new service. |
| F3 | Reuse `allocate_counts` 1.0.0 validation through the additive 1.1.0 equal-area wrapper. Transform full native footprints to EPSG:6933 and allocate source count times intersection area divided by full source-cell area. Preserve count semantics and NoData. AOI/polygon summaries return count, supported/valid area, density denominator, coverage, source/year/native and analysis resolution, method, unknown uncertainty and limitations. Check conservation on identical support with partial-cell allocation and allocated/unallocated totals. |
| F4 | Reuse retained stable OSM identities/categories/geometries, direct/100/300/500 m clipped context and existing LST/NDVI summaries. Add facility-selected population context on identical supported geometry. Unsupported categories/attributes, occupancy, medical vulnerability and outside-AOI completeness stay unknown. |
| F5 | Extend existing ingestion metadata, study snapshot, GIS feature/query, exposure and tile APIs additively. Add distribution/density layers to `gis.ts` and the existing MapLibre map; extend FeatureInspector/GisQueryTools/Understand linked selection. Reuse AppHeader, WorkspaceLayout, MapToolbar, timeline, legends, accessible tables, StatusNotice and local tokens. Preserve login/projects and selected-feature behavior. Abort stale requests; show loading/empty/unsupported/error states. |
| F6 | Extend authorized research envelopes with selection geometry, population run/hash/year/method/resolution/support, LST date/joint coverage and facility lineage; preserve REAL/SYNTHETIC classification and backend release/redistribution denial. No raw raster export until applicable terms are verified. |
| F7 | Targeted allocator/source/job/publication/API/privacy/gate/frontend tests and one bounded production login/project/map/exposure smoke. Sequential browser suites and unique screenshot/trace destinations. Rebuild only changed services when no jobs are active, preserving CA and volumes. Comprehensive acceptance/performance remain deferred; no full TH-032 suite or benchmark. Leave numeric origin running. |

Never clip a source footprint and assign its entire original count to the smaller
geometry. Do not bilinearly interpolate counts, renormalize missing support, or
present resampled pixels as new independent observations. Record transformed edge
handling and numerical tolerance. UTM EPSG:32640 remains the existing metre-buffer/authorization CRS; population areas and densities use equal-area EPSG:6933. The core bounds each call to 2500 source/target
cells; batching must partition support without duplicates. Unsupported larger
requests return an explicit reason, never silently truncated totals.

Distinguish valid zero, NoData, outside coverage, unsupported geometry, missing
source and scientific restriction. Partial known contribution is not a full-area
population estimate. Density over valid support identifies its denominator;
whole-selection density remains null where complete support is required. Do not
fill the candidate's approximately 7.93% AOI NoData with zero. Statistical
uncertainty remains unknown without actual evidence; conservation is numerical
correctness, not population validation.

For descriptive overlap, allocate population to intersections with accepted cells
of one selected published LST acquisition. Return population-weighted LST
distributions only on joint valid support, identifying population denominator,
joint area/coverage and missing contribution. Keep 2020 population, 2023 thermal,
independent optical and 2026 facility vintages separate. Residential estimates are
not people present at overpass. LST is not air temperature, body temperature,
UTCI, dose or health risk; no arbitrary health threshold.

No new persistence-based population claims under the DRAFT comparability policy.
An exploratory component selection cannot create an approved population-at-risk
classification. Named-hotspot exposure remains scientifically restricted; ordinary AOI/user-polygon single-date descriptions are a separate scope.

Require actual publication before DATA-POPULATION availability. Preserve every
project/member/AOI/run boundary and REAL/SYNTHETIC isolation. Manifest labels,
request parameters and software tests cannot approve scientific attestations.
Scientific/operational release remains denied without actual C/S/V/R evidence.
No morphology/DSM/forcing/shadow/cooling/health model, real-time occupancy,
scenario effectiveness, external publication or follow-on feature implementation.
