# Dynamic solar and partial building-shadow simulation

Owner DYNAMIC SOLAR AND SHADOW SIMULATION approval, 2026-12-16: local research
engineering and retained-building geometric execution only. SS0–SS6 are execution
checkpoints, not roadmap task IDs. No TH-033–046 definitions, dataset acquisition,
scientific validation or external release. Concept B remains the production authority.
Raw evidence: `.artifacts/shadow-simulation-2026-12-16/`.

| Checkpoint | Result |
| --- | --- |
| SS0 | Recovered candidate, continuation, retained solar/DSM utilities, morphology/facility/spatial services, Concept B and prior evidence. No interrupted engineering; roadmap ends at TH-032. Local `.agents` skills absent. Protected baseline saved; nine healthy services. |
| SS1 | Reused pvlib0.13.1 NREL SPA; explicit IANA civil-time conversion and UTC lineage, Asia/Dubai default, 15-minute steps, DST ambiguity/nonexistence rejection and independent published reference cases. |
| SS2 | Independent caster checks; metric oriented prism sweeps for concave/multipart/holed footprints; validated union, footprint subtraction and AOI/request clipping; explicit unsupported limits. |
| SS3 | Authorized read-only geographic API and private science path; AOI/polygon/building/facility-buffer receivers; bounded requests/computation and source/release isolation. No migration or persistent result. |
| SS4 | Same Concept B workspace/MapLibre: simulation controls, solar indicators, ground shadows/opacity, eligible/unknown/excluded layers, shared inspection/camera, geographic/facility support, partial limitations, debounced cancellation and result-paced playback. |
| SS5 | Focused software/API checks and affected API/science-api/web deployment. Browser evidence finalized below. No full regression/performance suite or raster optimization. |
| SS6 | Evidence, ADR0053, exact state/continuation, protected-state verification and prepared pedestrian candidate. Final completion is recorded only after retained screenshot verification. |

The authorized catalogue is `02a65d64-32ea-4350-bafc-fec62d6e195f`, OSM snapshot
2026-12-03T23:00:51Z. There are 193 building-tagged records: 192 valid footprints
and one point. Of the footprints, 78 have supported source top heights, 114 have
unknown heights; six known tops lack a supported compatible base. Independent
shadow checks admit **72 casters**. There are **121 excluded records**: 114 unknown-
height footprints, six unsupported bases and the building-tagged point. Counts
refer to source records/parts, not independently verified physical buildings.
Height sources/classes and exclusion reasons are retained per object. No unknown
height becomes zero and no levels become metres. Inventory completeness is UNKNOWN.

[ADR0053](../adr/0053-partial-geometric-building-shadows.md) documents the method:
NREL SPA geometric unrefracted solar position, azimuth clockwise from true north,
assumed altitude0m, modelled calendar Delta-T, disclosed study reference location.
The two published NREL cases pass at absolute 0.0001° tolerance; explicit Dubai/UTC
and DST checks pass. Night and elevation below5° return no direct-shadow geometry;
near-zenith projection tends to zero without an azimuth singularity affecting length.

Flat horizontal opaque vertical prisms use EPSG32640. A local WGS84 geodesic step
opposite solar azimuth accounts for UTM orientation/scale. Top displacement is
height/tan(elevation); base displacement is base/top times that vector. Endpoint
polygons and all exterior/interior edge sweeps preserve relevant concavity, parts
and courtyard holes. Full retained casters project before receiver clipping.

Union projected prisms before subtracting all mapped polygon footprints as an
assumed occupied-ground mask, then clip to authorized AOI/requested support. Areas
use EPSG6933. The whole-study union and requested intersection are distinct fields;
the modelled fraction denominator is AOI-supported requested area, including mapped
footprints. Footprint area is reported separately. Identical whole-AOI support reuses
the existing union, avoiding extra overlay vertices and cross-projection area drift.
No shadow length/geometry is silently truncated; documented bounds return reasons.

Actual 2026-12-16 results, explicit Asia/Dubai simulation time, whole AOI
8,930,273.93m², 72 supported casters:

| Local time | Azimuth / elevation | Modelled ground shadow union | Modelled fraction of AOI support |
| --- | --- | --- | --- |
| 09:00 | 131.0438° / 22.2849° | 457,831.67m² | 5.12674% |
| 12:00 | 174.4726° / 41.9974° | 279,406.24m² | 3.12875% |
| 15:00 | 222.5596° / 28.1121° | 452,084.41m² | 5.06238% |

These are partial model outputs, not complete observed shade coverage. Maximum
supported-caster projection at09:00 is712.50m; this does not establish exterior
inventory support. Existing school300mbuffer context returns13,060.95m² modelled
intersection on557,914.45m² receiver support; it infers no occupancy/health benefit.

Changed implementation:

- Science: new `packages/science/building_shadows.py` and focused fixtures;
  existing `services/science-api/solar_routes.py` adds authenticated bounded streamed
  `POST /internal/solar/shadows`; Dockerfile copies the new module/tests. Existing
  SPA/DSM/scenario behavior is retained. No dependency added.
- Spring: new `ShadowSimulationController`, focused validation tests and private
  `SolarService.shadows` adapter. `POST /api/v1/gis/shadows` reuses `StudyController`,
  `PublishedEvidence`, retained morphology height parsing and existing facility
  object/buffer semantics. Clients cannot supply caster inventories/heights.
- Frontend: new `ShadowSimulation.tsx`/tests, existing `StudyWorkspace`, `gis`,
  map identification and shared-token styles; additive OpenAPI/generated types,
  one focused desktop smoke. Existing workspace shell, MapLibre, inspector,
  selection, layer manager and 2D/3D camera remain authoritative.

The observation timeline remains independent from simulation time. A300msdebounce
coalesces interactive changes; aborted requests and a complete request key prevent
late geometry being displayed as current. Playback waits for the current result,
then advances15minutes after1.5s, with no request queue/year precomputation. It
stops at23:45 and on workspace/scope/date/zone/selection changes. Bounded private
work may finish after a client disconnect; no durable scientific job is created.

Focused commands/results (repository root unless stated):

```sh
# Additive contract generation and final freshness check: PASS.
python3 .artifacts/shadow-simulation-2026-12-16/extend-contract.py
npm --prefix packages/contracts run generate
npm --prefix packages/contracts run check

# Changed component checks: 8/8 PASS; TypeScript/Vite PASS.
npm --prefix apps/web test -- src/ShadowSimulation.test.tsx
npm --prefix apps/web run build
npm --prefix apps/web exec -- tsc --noEmit -p apps/web/tsconfig.json

# API runtime/package build and 7/7 focused Java checks: PASS.
THERMA_BUILD_CA_FILE=/dev/null docker compose -f compose.yaml -f .artifacts/shadow-simulation-2026-12-16/targeted.yaml build api api-test

# Science runtime build and 17/17 focused Python checks: PASS on final source.
THERMA_BUILD_CA_FILE="$PWD/.artifacts/shadow-simulation-2026-12-16/build-ca-public.pem" docker compose -f compose.yaml -f .artifacts/shadow-simulation-2026-12-16/targeted.yaml build science-api science-api-test

# Web-only runtime build: PASS; unchanged source reused after type-only contract correction.
THERMA_BUILD_CA_FILE=/dev/null docker compose build web

# Only affected services recreated, with zero active jobs and readiness completion.
docker compose up -d --no-deps --wait api science-api
docker compose up -d --no-deps --wait web
docker compose up -d --no-deps --wait science-api

# 4/4 focused read-only production API groups PASS on final deployed source.
docker compose run --rm --no-deps --entrypoint python -e WORKSPACE_API_URL=http://web/api/v1 -v "$PWD/tests/integration/check_shadow_simulation.py:/app/check_shadow_simulation.py:ro" -v "$PWD/packages/contracts/openapi.json:/app/openapi.json:ro" -v "$PWD/.artifacts/shadow-simulation-2026-12-16:/evidence" integration /app/check_shadow_simulation.py
```

Python checks cover published solar cases/timezone/DST, night/low-sun/zenith,
analytical length/direction, metric/convergence, concavity/multipart/holes,
elevated-base semantics, independent convex-box comparison, union/footprint
exclusion, clipping, unknown height, invalid geometry and exterior caster influence.
Private API authentication, schema/size bounds and retained solar fixtures pass.
Frontend checks cover terminology/nulls, explicit time, debounce, aborted late
responses, invalid support, playback pacing/exit and immediate layer clearing.
Java checks cover explicit time/bounds, geographic input, release denial, existing
authorization and private solar adapter. Production API verifies actual counts,
source classifications/hashes, same-CRS geometry containment/footprint exclusion,
independent PostGIS area/fraction, timezone equivalence, actual time changes/night,
polygon/building/facility receivers, authorization, project/source/SYNTHETIC
isolation and restricted purpose denial.

Retained failed attempts are explicit: initial test reference tolerance/float
comparison, JSX/type/test-selector mistakes; a build with no trusted gateway CA
failed TLS verification, then succeeded using public certificates exported from
the existing trusted system keychain without saved configuration changes. The first
API attempt ran before API readiness completed and returned502; later exact-source
checks passed. OpenAPI3.0nullable syntax was corrected to the repository's3.1type
unions. Containment assertions now use the calculation CRS: transforming sparse
edges to another CRS can change their straight-line interpretation. A failed
type-check invocation used the repository root instead of the web config; the
correct explicit path passed. Browser collapsed-control selector corrections are retained in distinct trace
directories. The real morning/midday/afternoon smoke then caught an omitted
shadow-mode condition around the existing camera; that condition was fixed and
only web rebuilt before the final bounded smoke. No failed attempt is counted as passing evidence.

Limitations remain explicit: incomplete external-AOI/unknown-height occluders;
unknown source accuracy, vertical/positional compatibility and physical part
semantics; assumed flat receiver and opaque vertical prisms; no terrain, crowns,
tree shadows, roof geometry, weather/refraction/transmission, complete sunlit
classification, shade duration, temperature, comfort, cooling, health, intervention
or pedestrian model. Unknowns remain null with reasons. Technical fixtures/smoke
do not independently validate real-world shadow accuracy. Comprehensive acceptance
and performance remain deferred.

All generated simulation map exports remain disabled; original population/export
and scientific guards remain backend-enforced. TH-012-E COMPLETED, S BLOCKED,
V NOT_PERFORMED, comparability DRAFT. No scientific acceptance, commit or publication.
The [pedestrian shading candidate](../product/PEDESTRIAN_SHADING_NEXT_CANDIDATE.md)
is prepared only; stop after this extension.

Final bounded production browser command:

```sh
BASE_URL=http://127.0.0.1:3001 THERMA_REAL_SHADOW_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' npm --prefix apps/web run test:e2e -- e2e/shadow-simulation.spec.ts --project=desktop --workers=1 --trace=on --output=../../.artifacts/shadow-simulation-2026-12-16/browser-accepted
```

PASS 1/1,19.4s test on final deployed source. The same bounded case verifies actual
source counts, opacity control, linked building inspector, changing solar/shadow
geometry, existing3Dcamera, geographic summary, missing heights, selected300mbuffer,
playback/workspace exit, unchanged LST observation selection and the same mounted
map. Final application page errors0, API HTTP errors0, storage recoveries0 and no
horizontal overflow. Earlier traces are retained separately; no concurrent browser
suite or shared trace output. This is a smoke, not comprehensive acceptance.

All six actual screenshots were visually inspected without editing. Each canonical
file is unique and its SHA256 matches the retained original in `browser-accepted`;
see `screenshot-index.json` and `finalization.json`.

| View | Actual canonical screenshot |
| --- | --- |
| Morning09:00 | [01-morning-simulation.png](../../.artifacts/shadow-simulation-2026-12-16/screenshots/01-morning-simulation.png) |
| Midday12:00 | [02-midday-simulation.png](../../.artifacts/shadow-simulation-2026-12-16/screenshots/02-midday-simulation.png) |
| Afternoon15:00 | [03-afternoon-simulation.png](../../.artifacts/shadow-simulation-2026-12-16/screenshots/03-afternoon-simulation.png) |
| Existing3Dcontext with projected shadows | [04-3d-projected-shadows.png](../../.artifacts/shadow-simulation-2026-12-16/screenshots/04-3d-projected-shadows.png) |
| Geographic shadow summary | [05-geographic-shadow-summary.png](../../.artifacts/shadow-simulation-2026-12-16/screenshots/05-geographic-shadow-summary.png) |
| Missing heights / partial support | [06-missing-height-partial-support.png](../../.artifacts/shadow-simulation-2026-12-16/screenshots/06-missing-height-partial-support.png) |

Final protection: database/source/publication/approval/migration fingerprints and23
local protected files match this request's baseline. Of104retained original-file
fingerprints,101currentfiles are unchanged; the three authorized additive source
changes are the science Dockerfile COPY extension, private solar/shadow route and
its test. Each exact original is retained and matches its original SHA256; existing
route/test prefixes are unchanged, and the Dockerfile differs only by copying the
two new source/test files. This is an explicit source-code delta, not an unreported
configuration change. `finalization.json` records every original/current hash.

Both archives and the3.0checksumfile match their retained originals. All801original
volumes remain, zero active jobs, nine healthy services at http://127.0.0.1:3001.
No source-data, configuration/credential, proposal version, migration, record or
volume change. No full regression/performance suite, raster optimization, new
dataset/dependency/service, commit or external publication. Original E/S/V/DRAFT
and population redistribution restrictions remain. SS0–SS6 complete; STOP after
geometric shadow simulation. Pedestrian shading is a prepared document only.
