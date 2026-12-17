# Vegetation and canopy — local research engineering

Owner authority: VEGETATION AND CANOPY INTELLIGENCE approval, 2026-12-16.
VC0–VC7 are execution checkpoints, not roadmap task IDs. Prepared scope reused;
no TH-033–046 definitions invented. Prior population, facility comparison and urban
morphology work remains complete. Concept B and existing security/data boundaries
are preserved. Comprehensive acceptance, performance and scientific review remain
separate and deferred/gated. Raw evidence: `.artifacts/vegetation-canopy-2026-12-16/`.

| Checkpoint | Result |
| --- | --- |
| VC0 | Recovered candidate/continuation/state, relevant publications/components and Docker baseline. No interrupted task; roadmap ends at TH-032. Local `.agents` skills absent. Existing working tree and fingerprints saved. |
| VC1 | Reconciled retained NDVI, historical classes, explicit vegetation tags,23parks plus3gardens, zero individual trees/canopy/vegetation heights; original dates/resolution/licences/hashes retained. |
| VC2 | Versioned bounded geographic vegetation/park union, coverage and historical class estimates for AOI, polygon and existing object/hotspot contexts; EPSG6933 area / EPSG32640 buffers, null/zero separation. |
| VC3 | Existing canopy/tree/height unsupported states integrated explicitly. One optional official ETH2020source assessed; no acquisition/new model/individual crown inference. |
| VC4 | Selected-date observed LST/NDVI, joint valid accepted-cell coverage, original population allocation, consistent facility comparison and explicit-threshold descriptive screening. |
| VC5 | Understand Vegetation mode in the same Concept B map/workspace; visibility/opacity/legends, linked selection, accessible inventory/candidate table, historical class bars/table, camera controls, coverage/source disclosures and generated-export guards. |
| VC6 | Focused checks and API/web-only local deployment. Final production browser/screenshot evidence below. |
| VC7 | Data/validation report, ADR0052, shadow candidate, exact evidence, protected-state comparison and atomic session/task/continuation finalization. |

Data evidence and limitations are in
[the availability report](VEGETATION_CANOPY_DATA_2026-12-16.md).
[ADR0052](../adr/0052-vegetation-canopy-local-research.md) records engineering
semantics. The next shadow scope is
[prepared only](../product/SHADOW_SIMULATION_NEXT_CANDIDATE.md).

The actual AOI is8,930,273.93m². Eleven explicit vegetation-tagged polygons provide
14,552.83m² union /0.16296%mapped coverage. Separate23park plus3garden polygons
provide191,072.48m² union /2.13960%ofsupport. Mapped inventory completeness is
UNKNOWN; these are neither observed total vegetation coverage nor canopy. Parks
may contain pavement; do not add source classes as independent vegetation totals.
No individual tree, crown geometry, crown diameter or vegetation height is present.
Actual tree count, canopy extent/fraction, vegetation height and total vegetation
coverage remain null with reasons. No vegetation extrusion is supported.

Retained NDVI is2023-09-30, native10m/SCL20m,699accepted100m cells /78.20237%original
accepted grid area. WorldCover2021is historical MODELLED classification, native
nominal10m,708accepted100m cell mixtures /79.20927%originalaccepted grid area. New
geographic class estimates weight these mixtures by clipped equal-area support;
no10mclass positions are recreated. Native nearly complete classification and
accepted published support are distinct. Missing/unaccepted cells are unknown.

The read-only integration pair uses2023-09-24LST and2023-09-30NDVI: joint accepted
support6,983,687.97m² /78.20239%. Other selected dates remain independent and
source-keyed. Descriptive region/vegetation means retain original source summaries,
QA, units, resolution, acquisition dates and hashes. No causal temperature/cooling,
air-temperature/UTCI, validated temporal change or personal risk inference.

Screening applies visible editable thresholds with AND logic over existing100m
cells. Users can enable lower mapped coverage/NDVI, higher observed LST and
estimated residential population on valid support. Required NoData is UNKNOWN,
excluded from candidates. Initial values are illustrative user choices, not reviewed
cutoffs; no composite score, health vulnerability, heat risk or planting suitability.
The broad test thresholds1/1/-100°C/0persons produced687supported candidates and
368UNKNOWN exclusions; this is a correctness fixture using actual data, not a policy
recommendation. The existing original population service reproduces each candidate
allocation. Population totals across overlapping facility buffers are never summed.

Changed backend: new `VegetationAnalysis`, `VegetationIntelligenceController` and
focused validation test; existing `FacilityComparisonController` adds shared
vegetation/park/historical context. New `POST /api/v1/gis/vegetation`; existing
`POST /api/v1/facilities/comparisons` extended additively. Existing Spring/PostGIS,
science population, source registry/publication authorization, tile server and
SeaweedFS are reused. No migration, job, source reprocessing, new service or dataset.

Changed frontend: new `VegetationIntelligence.tsx` and focused tests; existing
`StudyWorkspace`, `gis`, `useGisMap`, `FacilityComparison`, small shared-token CSS,
OpenAPI/generated types and one focused browser case. Existing workspace shell,
layer manager, inspector, study selection, table/chart styles and MapLibre remain.
NDVI uses the retained COG; bounded derived inventory/screening uses MapLibre
GeoJSON. Tree/canopy controls are visibly unavailable. Snapshot/print exports are
restricted for the vegetation analytical view/overlays; existing server export and
WorldPop redistribution guards are preserved. Metadata contains no bearer tokens,
credentials, private keys or signed URLs.

Focused commands and actual results:

```text
npm --prefix packages/contracts run generate
npm --prefix packages/contracts run check
  PASS: additive API contracts and generated types agree.
npm --prefix apps/web test -- src/VegetationIntelligence.test.tsx src/FacilityComparison.test.tsx src/GisPanels.test.tsx
  PASS:12/12 on feature source before numerical-display refinement.
npm --prefix apps/web test -- src/VegetationIntelligence.test.tsx
  PASS:6/6 on final vegetation source, including -0 display roundoff/null/negative handling.
  The7 unchanged facility/layer checks above are reused:13 distinct frontend checks.
THERMA_BUILD_CA_FILE=/dev/null docker compose -f compose.yaml -f .artifacts/vegetation-canopy-2026-12-16/targeted.yaml build api api-test web
  PASS: final API/web TypeScript/Vite builds and11/11focused Java checks.
THERMA_BUILD_CA_FILE=/dev/null docker compose build web
  PASS: only web rebuilt for the final display refinement; API/science unchanged.
cd apps/web && npx tsc --noEmit
  PASS: compact population summary contract refinement.
docker compose up -d --no-deps --wait api web
docker compose up -d --no-deps --wait web
  PASS: only affected services recreated; idle jobs and nine healthy services verified.
docker compose run --rm --no-deps --entrypoint python -e WORKSPACE_API_URL=http://web/api/v1 -v "$PWD/tests/integration/check_vegetation_intelligence.py:/app/check_vegetation_intelligence.py:ro" -v "$PWD/packages/contracts/openapi.json:/app/openapi.json:ro" -v "$PWD/.artifacts/vegetation-canopy-2026-12-16:/evidence" integration /app/check_vegetation_intelligence.py
  Initial:4/7PASS; park-context expectation corrected23→26, compact population schema
  corrected after omitting distribution, and facility equivalent-transform float tolerance corrected.
Same command with final arguments:
  VegetationRuntime.test_01_independent_equal_area_union_parks_and_semantic_separation
  VegetationRuntime.test_05_screening_explicit_thresholds_unknown_exclusion_and_population
  VegetationRuntime.test_06_facility_integration_identical_support_and_existing_population_restrictions
  Groups5and6PASS; area check transient503Project storage unavailable; no calculation failure.
Same command with only final argument:
  VegetationRuntime.test_01_independent_equal_area_union_parks_and_semantic_separation
  PASS:1/1; together7/7distinct API groups. Unchanged passing checks reused.
python3 scripts/check_status.py
  PASS:31completed,1blocked, no interrupted or pending task; original gates unchanged.
```

The API groups independently verify equal-area Shapely union/clipping, class
mixtures/valid denominator, LST/NDVI/joint accepted-cell statistics, AOI/polygon/
100/300/500mobject/hotspot support, boundary/outside/null/valid zero, explicit
screening and population allocation reproduction, facility consistency, anonymous/
outsider/other-source/SYNTHETIC isolation, restricted purpose409and population
export denial. Tests are engineering evidence, not scientific validation. No full
regression or performance suite, raster optimization, ingestion or scientific job.

The first build failed because the configured ephemeral public CA file was absent;
the successful invocation used normal certificate verification with a transient
`THERMA_BUILD_CA_FILE=/dev/null` override. No saved configuration, trust store,
credential or running infrastructure was changed. Initial TypeScript error typing,
contract/expectation failures and transient storage503attempts remain in raw logs.

Final production browser: PASS1/1onfinaldeployedsource;1.1min test /1.7min total.
The initial production attempt reached the real vegetation error/retry state after
an actual storage503; its trace is retained. The subsequent same bounded desktop
case passed1/1in1.3min on feature source before the final display-only refinement,
with all six actual screenshots and zero application page/API HTTP errors. Final
screenshot refresh uses a separate trace directory and the same single bounded
case; no concurrent browser suites or shared outputs. The existing retry control
can recover one initial storage503; any such event is explicitly recorded.

Screenshot index and protection finalization are added below after inspection.
Scientific invariants: TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability
DRAFT. OSM/ODbL, Copernicus Sentinel, ESA WorldCover/CC BY4.0 attribution retained;
WorldPop redistribution ambiguity and value/asset export denial unchanged. No new
canopy dataset, scientific attestation, external release, archive, commit or publication.
The shadow scope is a document only. Stop after vegetation/canopy engineering.


Final browser command (repository root):

```sh
BASE_URL=http://127.0.0.1:3001 THERMA_REAL_VEGETATION_INTELLIGENCE_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' npm --prefix apps/web run test:e2e -- e2e/vegetation-intelligence.spec.ts --project=desktop --workers=1 --trace=on --output=../../.artifacts/vegetation-canopy-2026-12-16/browser-final-recovery
```

PASS1/1: actual NDVI, tagged vegetation, park and screening layer rendering,
visibility/opacity, legends, shared geographic polygon and300mbuffer selection,
linked authoritative inventory inspector, observed LST/NDVI dates/resolution,
existing population coverage, facility vegetation table, unsupported/null indicators,
export guards, same mounted map and no horizontal overflow. Final trace HTTP errors
and any explicit existing-UI storage recovery are recorded in `runtime-checks.json`.
Final passing trace:0applicationAPIHTTPerrors,0storage recoveries, and no application page errors. The final screenshot-only refinement attempt in
`browser-final` had passed through facility capture before an actual storage503on
return to vegetation; it is retained separately. The final passing run makes at most
two explicit UI retries for this exact503reason, without bypassing authorization or
changing source data, infrastructure or service timeouts. No broad reliability or
performance claim follows from this bounded smoke.

All six canonical screenshots below are actual production captures, visually
inspected without editing. Each has a unique canonical path and SHA256 equal to
its retained original in `browser-final-recovery`; see `screenshot-index.json`.

| View | Actual canonical screenshot |
| --- | --- |
| Vegetation workspace | [01-vegetation-workspace.png](../../.artifacts/vegetation-canopy-2026-12-16/screenshots/01-vegetation-workspace.png) |
| Vegetation layers / screening | [02-vegetation-layers.png](../../.artifacts/vegetation-canopy-2026-12-16/screenshots/02-vegetation-layers.png) |
| Geographic vegetation summary | [03-geographic-vegetation-summary.png](../../.artifacts/vegetation-canopy-2026-12-16/screenshots/03-geographic-vegetation-summary.png) |
| Thermal vegetation context | [04-thermal-vegetation-context.png](../../.artifacts/vegetation-canopy-2026-12-16/screenshots/04-thermal-vegetation-context.png) |
| Facility vegetation context | [05-facility-vegetation-context.png](../../.artifacts/vegetation-canopy-2026-12-16/screenshots/05-facility-vegetation-context.png) |
| Coverage / unsupported indicators | [06-coverage-unsupported-indicators.png](../../.artifacts/vegetation-canopy-2026-12-16/screenshots/06-coverage-unsupported-indicators.png) |

Final protection: all original database fingerprints equal this request's baseline
and the retained morphology baseline. All104originalprotected-file hashes and23local
protected-file hashes match. Both archives and the3.0checksumfile match retained
original SHA256. All801originalvolumes remain;0activejobs;9healthyservices at
http://127.0.0.1:3001. No previously applied migration, configuration, credential,
source, proposal version or archive was modified. No scientific gate changed.
`finalization.json` records exact hashes/checks and screenshot origins.

Next scope recommends an explicitly partial, later-authorized geometric experiment
with the72supportedbuildingcasters,114unknown-heightfootprints and6unsupportedbases
kept explicit; no vegetation caster, verified terrain or complete external-occluder
support exists. No shadow simulation was implemented. Atomic VC0–VC7/session/task/
continuation evidence is saved. STOP after this engineering extension.
