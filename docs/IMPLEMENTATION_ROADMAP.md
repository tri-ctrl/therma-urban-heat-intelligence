# Owner-authorized dual-track amendment — 2026-12-05

[ADR 0019](adr/0019-dual-track-dependencies.md) and
[the revised dependency matrix and graph](ROADMAP_DEPENDENCIES.md) govern scheduling.
The table below preserves every original functional requirement and prerequisite.
TH-012-E satisfies engineering consumers; TH-012-S and TH-012-V remain scientific
and release gates. TH-014–TH-028 completion is scoped to research engineering;
scientific execution and release have separate typed dependencies in TASK_STATUS.json.
No scientific acceptance criterion has been removed.

# Eight-week POC roadmap
Conditional estimate for an experienced engineer with AI assistance. First milestone: real Heat Atlas and traceable context.

| Task | Week | Title | Original dependencies (retained audit) | Acceptance |
|---|---|---|---|---|
| TH-001 | 1 | Initialize repository and persistent agent state | None | Repository structure, pinned toolchain plan, state validator and CI skeleton pass |
| TH-002 | 1 | ARM64 Docker Compose infrastructure | TH-001 | Health checks for database, storage, API, worker and web; ARM64 smoke test |
| TH-003 | 1 | Design system and application shell | TH-001 | Six question navigation, responsive shell, keyboard and synthetic label tests |
| TH-004 | 1 | MapLibre workspace and AOI management | TH-002, TH-003 | AOI CRUD, geometry validation, project isolation and map selection tests |
| TH-005 | 2 | Data catalogue and custom uploads | TH-004 | Raster/vector/CSV fixtures, metadata and malicious archive rejection tests |
| TH-006 | 2 | Landsat discovery and ingestion | TH-005 | Authorized real UAE L2SP scene and verified manifest |
| TH-007 | 2 | Sentinel-2 and OSM adapters | TH-005 | Real optical and vector assets with licence and QA metadata |
| TH-008 | 2 | Job orchestration and provenance | TH-002, TH-005 | Lease, retry, cancellation, stale worker and atomic publication tests |
| TH-009 | 3 | LST processing and QA masks | TH-006, TH-008 | DN scaling, QA/nodata fixtures and real-scene output |
| TH-010 | 3 | COG and vector tile services | TH-008, TH-009 | Valid COG overviews, MVT and scoped tile access tests |
| TH-011 | 3 | Vegetation and land-cover analytics | TH-007, TH-008 | NDVI fixture and real land-cover coverage; no canopy inference |
| TH-012 | 3 | Hotspot and persistence detection | TH-009, TH-010 | Matched reference and persistence tests including missing/negative values; >=5 real comparable scenes or blocked |
| TH-013 | 4 | Urban object catalogue | TH-007, TH-005 | Stable IDs, categories, geometry and provenance |
| TH-014 | 4 | Spatial Context Engine | TH-012, TH-013 | Metric buffers, intersection, deduplication and coverage tests |
| TH-015 | 4 | Urban Heat Profile API and UI | TH-010, TH-011, TH-014 | Real selected hotspot profile with source and date |
| TH-016 | 5 | Heat Diagnosis Engine | TH-015 | Evidence-based association summaries and missing-data tests |
| TH-017 | 5 | Exposure Engine | TH-014, TH-015 | Facility counts, population conservation and proxy labels |
| TH-018 | 5 | Evidence and confidence UI | TH-015, TH-016, TH-017 | Every finding links to lineage and limitations |
| TH-019 | 6 | Configurable Recommendation Engine | TH-016, TH-017, TH-018 | Versioned rules and constraint/missing-input tests |
| TH-020 | 6 | Intervention Canvas | TH-019, TH-003 | Editable geometry, explicit run, accessible controls |
| TH-021 | 7 | Solar position and shadow modelling | TH-020, TH-008 | Known solar/shadow fixtures, missing height and low sun tests |
| TH-022 | 7 | Scenario and cost comparison | TH-021 | Baseline/proposal geometry, overlap union and cost assumptions |
| TH-023 | 7 | Investment Priority Engine | TH-019, TH-022 | Weight sensitivity, missing inputs and deterministic ranking tests |
| TH-024 | 8 | Impact Assessment workflow | TH-018, TH-008 | DiD fixture −4.5 K; insufficient control status; no invented impact |
| TH-025 | 8 | Scientific validation and regression tests | TH-023, TH-024 | Reproducibility, independent comparison where available, documented unmet validation gates |
| TH-026 | 8 | Performance, security and accessibility | TH-023, TH-024 | Measured local benchmarks, upload/RBAC and responsive keyboard tests |
| TH-027 | 8 | Government report and demo mode | TH-025, TH-026 | Evidence export, ten-minute demo and clear real/synthetic distinction |
| TH-028 | 8 | Release packaging and documentation | TH-027 | Clean install smoke test, reproducible release and unresolved limitations |
