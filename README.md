# THERMA 3.0 — Map-centric Urban Heat Intelligence

Local research software with an authenticated, persistent MapLibre study workspace.
The map connects published observations, layers, authoritative feature inspection,
hotspot profiles, urban context, temporary queries and immutable intervention
proposals. Engineering completion does not establish scientific acceptance.

On this host, open **[http://127.0.0.1:3001/](http://127.0.0.1:3001/)** after
startup. Use the numeric IPv4 address: Docker publishes on IPv4 loopback, and
another local application occupies IPv6 port 3001, so `localhost:3001` can hang
before reaching THERMA. See [startup troubleshooting](docs/DOCKER_DEVELOPMENT.md#frontend-address-and-blank-page-troubleshooting).

The application opens the real project connector at `/`; `/?workspace=projects`
remains supported. The isolated illustrative demo is explicitly selected at
`/?demo=synthetic`. `docs/design/prototypes/concept-b/index.html` is the owner-approved production
visual reference (Concept B — Urban Planning Studio). Concept A and C are not selected;
other prototypes remain archived. One shared React/MapLibre UI uses authorized data;
prototype fixtures never enter production. Future frontend changes follow Concept B.

Explore, Understand, Act, Impact and Data & Science share exact project/AOI/source/
component/object/proposal references and retain map camera across navigation.
The layer manager includes local light/dark backgrounds, COG LST/NDVI, QA grids,
historical WorldCover 2021, exploratory persistence/components, category-filtered
urban MVT and requested/clipped context. Source evidence, fixed units/domains and
missing-data reasons remain visible. Street/imagery require actual licensed,
administrator-approved compatible configuration; no external source is enabled by
default. The five retained thermal dates are in **2023**, not observational
coverage of the whole approved 2023–2026 study window. Optical dates are independent.

Available interactions include linked tables/inspectors, overlap identification,
actual-date playback, synchronized/swipe comparison, bounded polygon/radius queries,
metric measurement, shared-map proposal drawing/reopening/version comparison,
scoped display preferences and authorized JSON/geometry/annotated PNG/print views.
Research exports retain attribution, source dates, QA, lineage and restrictions.
Scientific and operational release remain backend-denied. Understand → Shadow simulation
provides explicitly partial flat-reference geometric shadows from retained supported
buildings, with independent simulation time and unknown-height/exterior-occluder
disclosures. It does not establish complete shade, thermal effects or real-world
accuracy. Calibrated cooling, impact and personal risk remain unavailable with reasons.
Owner-authorized TH-017 adds local WorldPop2020 population summaries and single-date
descriptive LST overlap; population redistribution stays disabled.

See [GIS requirements](docs/product/THERMA_3_GIS_REQUIREMENTS.md),
[workspace architecture](docs/architecture/MAP_WORKSPACE_ARCHITECTURE.md),
[acceptance evidence](docs/validation/GIS_ACCEPTANCE_PLAN.md) and
[local package guide](docs/LOCAL_RESEARCH_RELEASE.md).
The verified THERMA 2.0 archive is protected; GIS packaging uses the separate
`make gis-research-package` / `make verify-gis-research-package` targets after
acceptance. Final GIS checks and source verification are documented in
[TH-032 acceptance](docs/validation/TH-032-final-gis.md) and the
[actual screenshot index](docs/validation/TH-032-SCREENSHOTS.md). Full cold hydration
remains3.89–6.27s locally; the original3s target is not met. No external publication
or institutional production readiness is claimed.

Read AGENTS.md, SESSION_STATE.md, docs/PRODUCT_REQUIREMENTS.md, docs/UIUX_DESIGN.md, docs/02-architecture.md, docs/03-science.md, docs/04-data.md, docs/IMPLEMENTATION_ROADMAP.md and docs/TASK_STATUS.json. The 2.0 requirements and API contract override conflicting legacy details in the retained scientific and engineering references. The retained government references are historical research, not freshly verified access or endorsement.

Use docs/TASK_STATUS.json for current progress and the next dependency-ready task. Use START_CODEX.md for commands. The prototype is a design asset, not evidence that any implementation task is complete.

Read docs/DOCKER_DEVELOPMENT.md before implementation. Use compose.yaml and Makefile as the shared baseline. TH-002 records native ARM64 infrastructure validation. Custom inspection, durable jobs, public acquisition and observed Landsat LST processing are implemented. Project-scoped COG raster and PostGIS MVT serving plus exploratory A02 publication are implemented; research context, profile, diagnosis and facility indicators are available with missing-data and release gates; research scenario workflows preserve explicit unavailable scientific outputs. Run `make up`, `make smoke`, `make check` and `make integration`. Local port overrides and optional builder CA are described in `.env.example` and the Docker guide. No external deployment is configured.

Local authenticated boundaries and Data Studio are available at
`/` on the web service. Use the local development identity
fixtures described in docs/DOCKER_DEVELOPMENT.md. REAL and SYNTHETIC project
workspaces remain separate from the standalone synthetic design/demo view.
Task evidence records the actual tested features; custom-input structural readiness
never implies scientific validation or approval of real data acquisition.

In SYNTHETIC projects, select an AOI and READY dataset in Data Studio to run an
input audit, inspect job progress or cancel, and read its verified run manifest.
The audit checks original bytes and lineage; scientific review stays PENDING.
REAL projects support public Landsat/Sentinel/OSM acquisition against an exactly
approved AOI version. Data Studio offers source/date/cloud/scene controls and
leased jobs with cancellation and verified original-byte provenance. Consult task
evidence for actual provider acceptance; acquisition is not scientific validation.

Local database connection and migration ownership are documented in
[docs/LOCAL_DATABASE.md](docs/LOCAL_DATABASE.md). The sourced
[Al Reem Island AOI proposal](docs/study-areas/al-reem-proposal-v1/README.md)
is retained unchanged. The explicit user approval for that exact geometry and
June–September 2023–2026 study is recorded in
[approval.json](docs/study-areas/al-reem-proposal-v1/approval.json) and the database.

Published LST runs can be prepared as immutable COG/QA map layers in Data & Science.
Select the matching AOI and refresh map layers to view observed surface temperature,
100 m QA outlines, the fixed legend and exact cell table. Layer evidence links the
original run and technical COG checks. Scientific review stays PENDING and independent
validation NOT_PERFORMED; no air-temperature or UTCI inference is enabled.

Data & Science also computes NDVI from retained Sentinel originals and aggregates
ESA WorldCover 2021 as explicitly historical land-cover context. Vegetation layers
include a separate fixed NDVI legend, optical QA, class coverage, cell table and
source evidence. The 2021 classification does not represent the 2023–2026 study
period; paired inference and canopy fraction remain unavailable. See ADR 0014.

Selected REAL AOIs also expose published exploratory urban-relative persistence
with valid observation counts, area coverage, missing values and source evidence.
A02 jobs reuse existing LST grids through fenced durable execution and atomic
spatial publication. These sampled-date results are not matched nonurban SUHI or
long-term climatological evidence; weather comparability remains unestablished,
review PENDING and independent validation NOT_PERFORMED. See ADR 0016.

Selected REAL AOIs also expose the retained OSM urban object catalogue with stable
source identities, tagged categories, original geometries, snapshot/licence and
provenance. Complete crossing ways remain intact; duplicate boundary/area exports
are reconciled without counting the same source twice. OSM completeness is unknown
and historical alignment is false; mapped counts do not measure occupancy, canopy
or heat exposure. Scientific review stays PENDING. TH-012 parent/scientific comparability remain BLOCKED;
owner-authorized [ADR 0019](docs/adr/0019-dual-track-dependencies.md) separates its
verified engineering gate from scientific review and release. Eligible context and
profile implementation may proceed in research mode with all limitations intact.

Research spatial context intersects retained hotspot components with mapped urban
objects using metric100/300/500m buffers (or direct intersection), clipped union
areas/path lengths and explicit partial AOI support. OSM completeness remains unknown;
2026 objects cannot establish2023 occupancy or thermal causes. Full evidence and
limitations accompany each exploratory result. Backend services deny scientific and
operational release. See [dependency matrix](docs/ROADMAP_DEPENDENCIES.md) and
[TH-014 evidence](docs/validation/TH-014.md).

The selected research hotspot also has a descriptive profile: accepted component
LST/NDVI summaries with separate source timestamps, exploratory persistence,
historical WorldCover and the same nearby context. Missing canopy remains unknown;
paired inference and scientific/operational release remain disabled. Selecting a
context component updates the profile across all six questions.

Research diagnosis, facility indicators and finding-level evidence are implemented
under ADR0019; see [TH-016](docs/validation/TH-016.md), [TH-017](docs/validation/TH-017.md)
and [TH-018](docs/validation/TH-018.md). Actual population, paired vegetation/heat
relationships and predictive driver models remain unavailable with reasons. The
[targeted scientific supplement](docs/validation/TH-012-S-targeted-evidence.md)
records additional acquisition metadata, weather/reference gaps and classification
agreement. TH-012-S stays BLOCKED; policy DRAFT; validation NOT_PERFORMED.

Object-specific candidate screening now links retained mapped records to versioned
research rules, required checks and source evidence. Unknown site feasibility,
height, canopy, water and maintenance remain explicit gaps. No cooling or
authoritative recommendation is inferred. See [TH-019](docs/validation/TH-019.md).

Research intervention proposals, geometric solar position, footprint/assumed-cost
comparison, unranked priority and insufficient-control impact workflows are now
available. Independent-validation metadata and hashed research evidence exports
preserve all missing scientific inputs and release restrictions. See the task
validation reports, [ten-minute research demo](docs/RESEARCH_DEMO.md) and
[local research package guide](docs/LOCAL_RESEARCH_RELEASE.md). Engineering completion
never implies scientific acceptance; actual shadows, population/feasibility ratings,
impact and calibrated cooling remain unavailable without the required evidence.

## Local research population engineering extension

The existing Understand workspace includes WorldPop UAE2020 estimated residential
population distribution, density and single-date descriptive thermal overlap. Native
3 arc-second counts are preserved; allocation/density use EPSG6933 equal-area support.
About 92.07% of the approved AOI has valid source coverage; the remainder is unknown.
Known contribution on valid support is separate from an unavailable whole-area total.
This is modelled residential context, not actual occupancy, personal exposure, air
temperature, UTCI or health risk.2020 population, 2023 LST and 2026 facilities retain
separate provenance. Persistence-based exposure remains scientifically restricted.

Choose the population source in Layers, enable distribution/density and use Understand
for AOI, temporary polygon/radius geometry or an existing thermal cell/facility.
Existing facility context buffers remain100/300/500metres. Timeline changes select
one actual LST observation and invalidate obsolete overlap geometry. Population
assets/derived-value exports and affected map PNG/print exports are disabled pending
the exact product's CC BY/ODbL applicability; source metadata-only export is available.
See [engineering evidence](docs/validation/HUMAN_EXPOSURE_2026-12-12.md),
[ADR0049](docs/adr/0049-human-exposure-local-research-extension.md) and the
[additive Docker overlay](docs/DOCKER_DEVELOPMENT.md#th-017-local-population-extension-2026-12-12).
No new service, applied migration, scientific approval, release archive or external
publication is part of this extension. The numeric local origin remains unchanged.

## Local research urban morphology

Understand includes Urban morphology using the retained OSM inventory: 192 valid
footprint polygons, 78 source-reported heights and 114 unknown heights. Footprint
coverage uses EPSG:6933 unions; counts/density describe mapped records and do not
establish inventory completeness. 2D/3D MapLibre views, height availability,
geographic summaries and descriptive selected-date LST/NDVI context retain source
provenance and missing-data reasons. 72 records have supported base/top extrusion;
unknown/base-unsupported records stay footprints. 3D uses a flat local-ground
reference, not verified terrain or shadow simulation. No new dataset or release.
See [data completeness](docs/validation/URBAN_MORPHOLOGY_DATA_COMPLETENESS_2026-12-15.md)
and [engineering evidence](docs/validation/URBAN_MORPHOLOGY_2026-12-15.md).
