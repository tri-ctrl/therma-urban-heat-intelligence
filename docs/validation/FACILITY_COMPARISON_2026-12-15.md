# Facility comparison — local research engineering evidence

Owner approval covers FC0–FC6 only. No scientific validation or release approval.
No TH-033–TH-046 definitions. Completed F0–F7 and WorldPop ingestion reused.

FC0: Recovered existing bounded GIS feature search/category/pagination/inspection,
study-scoped selection, PopulationPanel/usePopulationMap and population summaries.
The retained population service already supports stable facility IDs and
100/300/500 m buffers. No interrupted roadmap task; no local `.agents` skills
directory. All nine services initially healthy; zero active jobs in retained
read-only preservation capture. Existing working tree saved and preserved.

Decisions: [ADR0050](../adr/0050-facility-comparison-local-research.md).
Commands and targeted results will be recorded below as executed. Full TH-032,
population ingestion/conservation suites, performance and raster optimization are
outside this extension.

FC1–FC4 implementation:

- Reused FeatureTable's bounded name/tag/source search, supported categories,
  cursor pagination and FeatureInspector. Additive `withinStudy` and WGS84 `bounds`
  query parameters filter retained geometry by the authorized AOI/current map area.
  No category completeness or new healthcare classification is inferred.
- StudyProvider holds at most five distinct facility ID/catalogue references in
  memory. Project, AOI or catalogue changes reconcile them immediately. Existing
  authoritative feature responses resolve names, categories, source provenance,
  geometry and missing attributes; no fabricated names or downloaded inventory.
- `POST /api/v1/facilities/comparisons` uses an existing-convention DTO, exact
  published-source/project/AOI authorization, one shared source/radius tuple, a
  two-request capacity limit and sequential facility calculations. It preflights
  every facility identity and reuses PopulationController.summary unchanged.
  Buffer area is capped by the existing 25 km² limit; population source/thermal
  cell and response limits are inherited. No service, migration or persisted
  comparison was added.
- Concept B Understand mode reuses WorkspaceLayout, FeatureTable, FeatureInspector,
  StatusNotice, timeline/layer controls, PopulationPanel and the same WorkspaceMap.
  FacilityComparison adds discovery actions, selected-count/remove/clear controls,
  shared LST/NDVI/radius controls, descriptive sorting, table-to-map selection,
  zoom/fit and selected markers/requested/clipped buffer outlines. The population
  source remains shared with the existing Layers selector.
- Keyed response state and AbortController clear old results as selections,
  sources or radius change. Missing sources, zero valid support, valid zero,
  NoData, AOI clipping and restricted purposes remain distinct.

Supported indicators: stable identity/categories/available source name; buffer;
requested and AOI-supported EPSG:6933 areas; area-weighted observed LST mean/min/max;
NDVI mean; accepted published-cell LST/NDVI valid coverage; estimated residential
population and density **on valid population support**; whole-buffer population
only when fully supported; population-valid area/coverage; LST/population joint
support/coverage; source hashes, timestamps, reference years, native support and
method evidence. LST/NDVI coverage denominators are AOI-supported area; population
and joint coverage also use that clipped denominator. AOI coverage separately
identifies the supported fraction of each requested buffer. Original within-cell
QA is retained in source evidence; no subcell valid location is invented.

Pairwise requested and AOI-supported overlap areas are disclosed without summing
population. Source dates and differing valid supports are explicit. No composite
score, occupancy/facility-user estimate, measured canopy inference, health/risk
ranking, causal model or validated temperature claim was added.

Restrictions: comparison is local RESEARCH only; scientific/export purposes are
backend-denied. No comparison-value export route is added. Existing population
export denial and metadata-only envelopes remain; generated map PNG/print controls
and execution guards also reject active population comparisons when population
layers are hidden. Ordinary browser printing excludes the comparison panel.
Local test screenshots are owner-requested research evidence, not a product export
mechanism. Required WorldPop/OSM attribution is retained. Release archives and
packaging rules are unchanged. E COMPLETED, S BLOCKED, V NOT_PERFORMED, policy DRAFT.

Targeted commands/results (working directory is the repository unless stated):

```text
npm --prefix packages/contracts run generate
  PASS; additive DTOs and geographic filters generated.
npm --prefix packages/contracts run check
  PASS; retained log contract-check-accepted.log.
npm --prefix apps/web test -- src/FacilityComparison.test.tsx src/StudyContext.test.tsx src/GisPanels.test.tsx src/PopulationContext.test.tsx
  PASS 14/14; web-targeted-accepted.log.
docker compose -f compose.yaml -f .artifacts/facility-comparison-2026-12-15/targeted.yaml build api api-test web
  PASS; affected-build-accepted.log. Targeted Java 7/7; API package and web TypeScript/Vite production builds pass.
docker compose up -d --no-deps --wait api web
  PASS; local-deploy-accepted.log. Only the two affected runtime services recreated.
docker compose run --rm --no-deps --entrypoint python -e WORKSPACE_API_URL=http://web/api/v1 -v "$PWD/tests/integration/check_facility_comparison.py:/app/check_facility_comparison.py:ro" -v "$PWD/packages/contracts/openapi.json:/app/openapi.json:ro" -v "$PWD/.artifacts/facility-comparison-2026-12-15:/evidence" integration /app/check_facility_comparison.py
  PASS 5/5 in 23.554 s; api-targeted-accepted.log. Existing integration image reused; no ingestion or full acceptance suite.
python3 scripts/check_status.py
  PASS; state-validator.log.
python3 -m unittest discover -s tests -p test_state.py
  PASS 6/6; state-tests.log.
python3 -m unittest discover -s tests -p test_dependencies.py
  PASS 7/7; dependency-tests.log.
```

The temporary Docker test overlay changes only the test-stage command to select
FacilityComparisonTest, PopulationPolicyTest and AuthorizationTest. Shared
compose.yaml, Makefile, runtime Dockerfiles and configuration remain unchanged.
The host Maven attempt failed because its configured internal mirror could not
resolve; the standard Docker build path passed. Initial fixture URL and export DTO
errors, a missing internal feature-method compatibility overload, timestamp
serialization and nullable missing-coverage contract failures were corrected;
all failed attempts remain retained. No failed result is reported as a pass.

The actual API fixture compares three retained schools, checks exact equality with
their existing population summaries, changes shared radii, validates null/missing
sources and checks authorization/REAL–SYNTHETIC isolation/restricted outputs. Real
coverage and source results are retained in `real-comparison-300m.json` as local
research evidence. Scientific accuracy is not established by these software checks.

Next candidate only: [descriptive urban morphology scope](../product/URBAN_MORPHOLOGY_NEXT_CANDIDATE.md).
Implementation is not started or authorized by this extension.

FC5 production browser command (`apps/web` working directory):

```text
BASE_URL=http://127.0.0.1:3001 THERMA_REAL_FACILITY_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' npm run test:e2e -- e2e/facility-comparison.spec.ts --project=desktop --workers=1 --output=../../.artifacts/facility-comparison-2026-12-15/browser-accepted
  PASS 1/1; case 35.9 s, total 48.5 s; browser-accepted.log.
```

One successful bounded desktop smoke used the existing authenticated REAL study
and retained schools. It checked discovery name/category filtering, two selections,
actual map marker inspection, duplicate prevention, linked table/active highlight,
fit, 500 m shared buffer, shared LST observation change, partial coverage and
overlap disclosures, removal/clear, guarded PNG/print and the same mounted map.
Assertions passed for zero application page errors, zero API HTTP errors and no
document horizontal overflow. An earlier exact-label selector attempt timed out
before entering comparison; its snapshot shows the control present. The corrected
role/name selector passed with production source unchanged. That failed attempt
and trace remain under `browser-production/`; accepted captures are separate under
`browser-accepted/`. No previous browser suite or benchmark was repeated.

Five actual screenshots were visually inspected and copied to unique canonical
paths. Every SHA256 equals its retained accepted-browser original; see
`.artifacts/facility-comparison-2026-12-15/screenshot-index.json`.

| View | Canonical screenshot path |
| --- | --- |
| Discovery | `.artifacts/facility-comparison-2026-12-15/screenshots/01-facility-discovery.png` |
| Multiple selection | `.artifacts/facility-comparison-2026-12-15/screenshots/02-multiple-facility-selection.png` |
| Comparison table and map | `.artifacts/facility-comparison-2026-12-15/screenshots/03-comparison-table-map.png` |
| Shared 500 m radius | `.artifacts/facility-comparison-2026-12-15/screenshots/04-shared-buffer-500m.png` |
| Partial coverage and overlap | `.artifacts/facility-comparison-2026-12-15/screenshots/05-partial-coverage-disclosure.png` |

FC6 preservation evidence is `preservation-before.json`, `preservation-after.json`,
`preservation-result.json`, `runtime-final.jsonl` and `finalization.json` in the
same task artifact directory. Exact capture command:
`python3 scripts/gis_preservation.py .artifacts/facility-comparison-2026-12-15/preservation-after.json`.
All 104 retained protected hashes, both release archives, current original data/
source/approval/manifest/migration fingerprints and all 801 original volumes are
unchanged. All 150 retained proposal versions match original row hashes.
Scientific gates equal the saved baseline exactly. Nine services are healthy;
zero active jobs. No credentials, configuration, dataset, proposal or approved
AOI was changed; no commit, publication or release archive was created.

Engineering blockers: none. Product-specific population redistribution,
scientific validation/release and unsupported source attributes remain restricted.
Comprehensive acceptance and performance are deferred, with the existing cold-load
target gap unchanged. Only the affected API/web runtime services were rebuilt and
recreated. Final source was unchanged after passing builds/tests/browser checks;
those results were reused during documentation finalization.

Changed production/API surfaces: StudyContext, StudyWorkspace, FeatureTable in
GisPanels, FacilityComparison (new hook/panel/map overlays), useGisMap,
ResearchExports and study.css; GisController geographic filters and
FacilityComparisonController (new adapter); additive OpenAPI/generated types.
PopulationController, PopulationPanel/usePopulationMap, scientific calculations,
ingestion, migrations, configured sources, runtime Compose baseline and release
packaging were reused unchanged.

Stop after facility comparison engineering. Urban morphology remains a proposal.
