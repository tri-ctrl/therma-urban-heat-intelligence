# Docker development contract

Local research packaging and clean installation are documented in
LOCAL_RESEARCH_RELEASE.md. `make research-package` / `make verify-research-package`
produce a bounded deterministic source bundle without private environment or runtime
data/volumes. TH-020–TH-027 research workflows and exports preserve explicit missing
scientific inputs and release denial; consult task evidence for actual acceptance.

TH-021 adds pinned pvlib geometric solar calculation to the private science API.
Build `science-api science-api-test api api-test web web-test integration`, then
replace only `science-api api web` when no jobs are active. The existing opt-in
`check_scenarios.py` / `scenarios.spec.ts` now verify assumed-time solar position,
null real shadow/shade hours, provenance and release denial. No DSM/imagery download
or real shadow job is enabled. ALG-011 bounds and required sources are in ADR0029.

TH-019 adds object-specific research screening with no migration or ingestion.
Build `api api-test web web-test integration`, start only `api web` when idle, then
run read-only `check_recommendations.py` with `THERMA_REAL_RECOMMENDATIONS=1` and
`WORKSPACE_API_URL=http://web/api/v1` in the integration service. Browser acceptance
uses `THERMA_REAL_RECOMMENDATIONS_UI=1` and `recommendations.spec.ts`. Use the
retained exact approved REAL study. Rule review, site constraints and restricted
release remain separately gated; missing constraints never authorize execution.

This package contains local infrastructure, authenticated project/catalogue APIs,
bounded custom-input inspection and a durable job consumer. Web serves React/Vite
via nginx. The worker supports a SYNTHETIC input audit, approved public acquisition and
observed Landsat LST with verified provenance. LST result review remains PENDING;
later scientific engines are unavailable. The tile server now uses private TiTiler COG and PostGIS MVT endpoints. Consult TASK_STATUS.json for actual build and
runtime evidence; infrastructure readiness does not imply scientific functionality.

## Commands
Use Docker Desktop with Compose v2.24.4+ on Apple Silicon (`!reset` port overrides are used by integration tests). The observed daemon has 13.78 GiB; scaffold memory limits are reduced to fit, with a 2 GiB worker limit. Benchmark scientific processing before increasing memory/concurrency. No forced amd64 emulation. Image platform inspection is recorded in image-manifests.json; Dockerfiles and Compose pin image digests. The native PostgreSQL/PostGIS build and version decision are in ADR 0003.

- `make config` validates Compose.
- `make infra` starts infrastructure only.
- `make start SERVICE=science-api` starts one service and its declared dependencies.
- `docker compose -f compose/science-api.yaml up -d --build science-api` is equivalent; explicit service name is mandatory because these entrypoints include the shared full graph.
- `make up` starts all runtime services; test profile remains disabled.
- `make test SERVICE=api` builds the test stage and runs tests without cache.
- `make test-all` builds all test stages; web runs TypeScript/Vite build and Vitest component tests.
- `make smoke` checks HTTP, PostGIS, Redis and worker liveness after startup.
- `make down` preserves volumes. Never use down -v without approval.
- `make check` runs state and repository checks plus Compose validation.
- `make integration` builds and starts a unique isolated project without published ports, verifies readiness, authenticated signed S3 requests, dependency outage/recovery and persistence across container recreation. Stops test containers and retains every volume, including test-only volumes. Exact command logs are under `.artifacts/therma-it-*/commands.log`.

Host ports: web 3000, API 8080, science API 8000, tiles 8001, PostgreSQL 55432, Redis 56379, S3 8333. Worker 8002 is internal. Container DNS uses service names and container ports. All published ports bind loopback. Default credentials are local-only; S3 JSON credentials are fixed development fixtures, not automatically interpolated from .env. Do not use for shared or production deployment.

Ports are configurable through `.env.example`; copy only to a new `.env` and
preserve existing configuration. On this host ports 3000 and 55432 were occupied,
so local `.env` selects web 3001 and PostgreSQL 55433. Internal URLs are unchanged.
`make smoke` discovers the actual published ports from Compose. Do not stop other
projects to free ports. The integration graph publishes no host ports.

If a corporate gateway replaces TLS certificates, set `THERMA_BUILD_CA_FILE` to
an already trusted public CA PEM. Compose supplies it as an optional BuildKit
secret to Java and pip builders; verification remains enabled. Default `/dev/null`
requires no additional trust material on public networks. Never commit local CA
files or private keys. See ADR 0003 for the observed environment and trust decision.

If Compose reports `failed to stat /tmp/therma-build-ca.pem`, the configured
public CA file is missing before the build starts. Restore the already trusted
gateway certificate at the path selected by `THERMA_BUILD_CA_FILE`; preserve the
rest of `.env` and keep TLS verification enabled. On this host the original
Cloudflare Gateway CA is available in the macOS System keychain. A `/tmp` copy
can disappear after a restart or temporary-file cleanup. See the
[verified recovery](validation/DOCKER-BUILD-CA-2026-12-16.md) for exact commands.

## Mandatory implementation gates
TH-001: preserve prototype and scaffold, validate dependency graph and Compose configuration; pin toolchain and create CI. TH-002: verify native manifests, build every runtime/test target, run individual and full-stack starts, implement authenticated S3 bucket initialization and signed put/get/delete round-trip, add SeaweedFS readiness check, replace API TCP check with HTTP readiness, add dependency-aware readiness and failure recovery, verify persistent volumes. Add a separate isolated integration project with ephemeral volumes and non-conflicting ports before destructive integration tests. Record exact commands and results. No task completion from scaffold health alone.

TH-003: replace nginx prototype with React/Vite multi-stage build and Vitest/Playwright tests; retain original prototype as reference. Configure same-origin reverse proxy for API and tiles. TH-008: replace worker placeholder with leased job consumer and heartbeat; test cancellation and restart. TH-009: install pinned ARM64-compatible GDAL/Rasterio stack and scientific fixtures. TH-010: replace tile placeholder with actual TiTiler and COG/MVT integration tests. Each subsequent task must extend service tests and run relevant integration checks. Never fake readiness or scientific results.

Use internal URLs postgres:5432, redis:6379, seaweedfs:8333, api:8080, science-api:8000, tile-server:8001. Infrastructure configuration is wired into dependency readiness; domain authentication and project-scoped data operations remain for subsequent tasks. Liveness alone is never evidence of readiness or scientific functionality.

## Frontend verification

`apps/web` uses exact npm versions and `package-lock.json`; install with `npm ci`.
Run `npm run build` and `npm test` from that directory. For browser acceptance,
install Chromium with `npx playwright install chromium` (Linux CI also needs
`--with-deps`). With the full stack running, set `BASE_URL` to the actual web URL
and run `npm run test:e2e -- --workers=3`. Optional
`PLAYWRIGHT_CHROMIUM_EXECUTABLE` selects an existing native Chromium binary.
Without `BASE_URL`, the suite launches Vite preview from an existing production
build, and skips only the proxy integration test. Browser tests cover 1440, 1024
and 390 px; generated screenshots and traces are under `apps/web/test-results`.
Nginx proxies `/api/` and `/tiles/` on the same origin. No external fonts, basemap
or artificial live feed are required. The original prototype stays unchanged.

### Frontend address and blank-page troubleshooting

Open **http://127.0.0.1:3001/** on the current host. For another installation,
use `http://127.0.0.1:<THERMA_WEB_PORT>/` with its configured published port
(default 3000). Use that same numeric origin for browser acceptance `BASE_URL`;
it matches the configured identity issuer and Docker's IPv4 loopback binding.

`localhost` can select `::1` even when Docker publishes only on `127.0.0.1`.
On 2026-12-11, Zalo owned the IPv6 listener on port 3001 and accepted connections
without returning THERMA HTML. Chrome remained blank at `localhost:3001`, while
the existing Docker application, authentication and REAL map worked at the numeric
address. Diagnose that host-level difference before changing frontend code:

```sh
lsof -nP -iTCP:3001 -sTCP:LISTEN
curl -4 --noproxy '*' --max-time 5 -I http://localhost:3001/
curl -6 --noproxy '*' --max-time 5 -I http://localhost:3001/
```

Use the numeric application URL without changing credentials, port bindings or
the other application. The web health check fetches `/` inside its container;
a 200 response does not test host DNS, IPv6 routing, JavaScript or sign-in.
TH-032 used the same Docker image through `127.0.0.1`, so it did not exercise the
conflicting hostname. See [incident evidence](validation/TH-032-production-startup.md)
and [ADR 0043](adr/0043-canonical-local-frontend-origin.md).

## Local project authentication and boundaries (TH-004)

Database update (2026-12-04): follow [LOCAL_DATABASE.md](LOCAL_DATABASE.md) for
the reused local database, restricted application role and required private
environment credentials. `database-init` bootstraps the role before API/Flyway;
V1–V4 share the preserved `control.flyway_schema_history` while new shared
application objects use `therma`. Runtime connections no longer use the database
superuser. The older host-port defaults above are overridden by local `.env`.

Open `/?workspace=projects` on the web service and sign in with local fixture
`planner` / `local-planner-only`. Create an explicitly REAL or SYNTHETIC project.
Use the map or coordinate editor to create AOIs. Existing synthetic-demo metrics
remain isolated. Realm users and subjects persist in `identity-data`; never
remove that volume to change configuration. Realm import applies only on first
startup. The browser client allowlists ports 3000 and 3001 on localhost/127.0.0.1;
use 127.0.0.1 for the configured issuer. The internal IDP is not separately published.
Only the local integration client supports password grants.

Build `docker compose build api api-test web web-test integration`, then start
`docker compose up -d --wait api web`. Run
`docker compose --profile integration run --rm --no-deps --entrypoint python integration check_workspace.py`
for running OIDC/API/PostGIS and OpenAPI response validation. `make integration`
also executes this suite in its isolated project before dependency outage tests.
No persistent volumes are deleted. Browser acceptance uses the command documented
above and now exercises local OIDC login and AOI CRUD at all three viewport sizes.

## Custom input inspection (TH-005)

The science API now includes authenticated private upload/inspection routes;
analysis/job/tile services still have the later-task limitations recorded above.
Build `docker compose build api api-test science-api science-api-test web web-test integration`,
then `docker compose up -d --wait api science-api web`. The native Fiona build needs
GDAL development libraries and takes several minutes on its first uncached build.
No amd64 emulation is used. Default development internal-service credentials are
fixtures, and child decoders receive none of them.

Run `docker compose --profile integration run --rm --no-deps --entrypoint python integration check_catalogue.py`.
To exercise nginx as well, add `-e WORKSPACE_API_URL=http://web/api/v1` before the
integration service name. This tests actual upload bytes, private S3 retention,
checksums, mappings, project scope, malicious archives and every initial format.
`make integration` includes this suite in the isolated project. Browser tests also
exercise the Data Studio form. All fixtures are explicitly SYNTHETIC, including
the tiny native GeoTIFF/GPKG/shapefile files and their SHA-256 manifest under
tests/fixtures/uploads. See ADR 0007 and task validation evidence for actual results.

## Job orchestration (TH-008)

The worker now consumes durable Java-owned leases. Scientific algorithms and tiles
retain their later-task limitations. Build `docker compose build api api-test
science-api science-api-test science-worker science-worker-test web web-test integration`,
then start `docker compose up -d --wait api science-api science-worker web`. The
worker uses the internal API and private S3; it never writes control tables.
Readiness includes recent control-plane contact from its consumer thread.

For deterministic protocol acceptance, stop only `science-worker`, run
`docker compose --profile integration run --rm --no-deps --entrypoint python integration check_jobs.py manual`,
then restart it with `docker compose up -d --wait science-worker` and run the same
integration command with `check_jobs.py consumer`. Always restart the worker even
if manual acceptance fails. The manual suite owns its fixture clocks and seeds
one interrupted attempt; the consumer suite checks real processing and recovery.
`make integration` handles these steps in its isolated project and retains volumes.
The SYNTHETIC Data Studio offers input audit, progress/cancel controls and manifest
inspection when a study AOI and READY dataset are selected. REAL scientific jobs
are unavailable. All orchestration results remain scientifically PENDING.

## Approved public acquisition (TH-006 / TH-007)

The exact Al Reem v1 decision is in
`docs/study-areas/al-reem-proposal-v1/approval.json`. The original proposal stays
unchanged. Flyway V5 adds a separate immutable study approval and acquired-asset
catalogue in `therma`; no existing database, role, history or volume is replaced.
Build `docker compose build api api-test science-api science-api-test
science-worker science-worker-test integration web web-test`, then start affected
services with `docker compose up -d --no-deps --wait api science-api science-worker web`.
The worker mounts the existing optional `build_ca` secret as a runtime public CA
bundle for HTTPS download verification when the local gateway requires it.
TLS certificate verification stays enabled; no new credentials are needed for
these public providers. Local `.env` and all database settings stay unchanged.

REAL Data Studio supports approved-AOI acquisition, date/cloud/scene parameters,
progress/cancellation and verified run evidence. The canonical API includes
`POST /api/v1/ingestion/runs` and `GET /api/v1/ingestion/assets`. JSON scientific
parameters additionally expose coverage, uncertainty, cloud distance and bounded
catalogue page limits. Scope expansion, unapproved versions and synthetic
projects fail closed. OSM is always a current context snapshot, with historical
alignment and completeness explicitly unknown. No scientific result is implied.

Opt-in acceptance downloads actual public observations into the approved local
REAL project and preserves the outputs. It also grants the authenticated local
planner fixture access to that project. Do not run it in an unapproved project:

```sh
docker compose --profile integration run --rm --no-deps \
  -e THERMA_REAL_ACQUISITION=1 --entrypoint python integration check_acquisition.py
```

`THERMA_ACQUISITION_PROVIDERS=LANDSAT`, `SENTINEL2` or `OSM` selects providers.
Stable idempotency keys resume successful or interrupted acceptance. A failed
terminal job stays in history; `THERMA_ACQUISITION_RUN_SUFFIX` permits an explicit
new test attempt after a correction. No original objects are deleted. The normal
isolated integration suite performs no externally approved acquisition.

The worker additionally installs native `osmium-tool` for the licensed Geofabrik
fallback when public Overpass context requests fail. Native extraction/export
subprocesses have explicit memory/CPU/file/time bounds and receive no application
credentials. Source PBF and provider checksum are retained with the local context;
export diagnostics are preserved. The REAL Data Studio includes a paginated
public-asset catalogue and bounded scrollable manifest evidence. See ADR 0010.

## Scoped COG and MVT serving (TH-010)

Build `docker compose build api api-test science-api science-api-test science-worker
science-worker-test tile-server tile-server-test web web-test integration`. Start
with `docker compose up -d --no-deps --wait api science-api science-worker tile-server web`
when infrastructure is already healthy; this preserves the existing bootstrap,
configuration and every volume. V6 adds only published tile cells and indexes.

POST `/api/v1/analysis/tiles/runs` prepares display layers from a published LST run
using the existing cancellable leased jobs. The originals remain unchanged. Select
the matching AOI and use Refresh map layers. Raster and QA outlines, a fixed
20–65 °C legend, dates, scientific limitations, paginated cell values and source
manifest are available. Raster display is nearest; overview averages support display
only. The tile service exposes no public arbitrary-URL TiTiler routes. Use the
project-authorized `/api/v1/tiles/raster/{z}/{x}/{y}` and vector counterpart with
projectId/runId; tokens stay in memory and never enter tile URLs. Responses are
no-store. QA nulls remain transparent/explicitly missing, never zero temperature.

Run `docker compose --profile integration run --rm --no-deps -e THERMA_REAL_TILES=1
-e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_tiles.py`
only against the existing exact approved local study. This reuses the existing
LST and idempotent COG run without downloading sources. Fresh isolated integration
runs privacy checks and skips the real-data test explicitly. For real browser
acceptance set `THERMA_REAL_TILES_UI=1` with the BASE_URL/Chromium variables above
and run `npm --prefix apps/web run test:e2e -- tiles.spec.ts --workers=3`.

## Vegetation and historical classification (TH-011)

Build `docker compose build api api-test science-api science-api-test science-worker
science-worker-test tile-server tile-server-test web web-test integration`. Start
affected services with `docker compose up -d --no-deps --wait api science-api
science-worker tile-server web` when no project job is active. V7 is additive;
all existing database configuration, originals, thermal cells and volumes remain.

Select an acquired Sentinel red original in Data & Science and compute NDVI and
historical land cover. The job reuses the matching red/NIR/SCL product, acquires
the public WorldCover v200 2021 N24E054 Map once and retains full provenance.
Source and result reproduction in the separate science API gates atomic
publication. Historical alignment remains false and canopy remains unavailable.
NDVI raster and optical QA overlays are opt-in; cell tables and evidence are
available under Vegetation & land cover for the selected AOI.

Opt-in real acceptance reuses the exact approved local study and successful job:

```sh
docker compose --profile integration run --rm --no-deps \
  -e THERMA_REAL_VEGETATION=1 -e WORKSPACE_API_URL=http://web/api/v1 \
  --entrypoint python integration check_vegetation.py
```

Use `THERMA_REAL_VEGETATION_UI=1` with the existing BASE_URL and Chromium settings
for `npm --prefix apps/web run test:e2e -- vegetation.spec.ts --workers=3`.
Normal isolated integration performs privacy checks without real acquisition.
Never refresh affected containers during real acceptance or an active job.

## Exploratory persistence jobs (TH-012)

A02 reuses published A01 grids. Build api/api-test, science-api/science-api-test,
science-worker/science-worker-test, web/web-test and integration with Compose.
V8 adds separate hotspot tables; prior migrations and datasets remain unchanged.
Replace affected services only when there are no active jobs. Read-only published
persistence evidence is available in the selected REAL AOI workspace.

Real acceptance reuses the successful retained run without processing again:
`docker compose --profile integration run --rm --no-deps -e THERMA_REAL_HOTSPOTS=1
-e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_hotspots.py`.
The optional THERMA_HOTSPOT_MANUAL=1 mode is a one-time retry fixture requiring a
stopped idle consumer and a new queued acceptance key; do not rerun it against the
already successful key. The ordinary isolated suite tests privacy without real
acquisition. For real browser checks use THERMA_REAL_HOTSPOTS_UI=1 and
`npm --prefix apps/web run test:e2e -- hotspots.spec.ts --workers=3` with the existing
BASE_URL/Chromium variables. Scientific comparability is not established by these
technical tests. Every volume and source acquisition remains retained.

## Retained OSM object catalogue (TH-013)

Build `api api-test science-api science-api-test science-worker science-worker-test
web web-test integration` with Compose. With no active jobs, start affected services
using `docker compose up -d --no-deps --wait api science-api science-worker web`.
Additive V9 creates only `therma.urban_object`; V1–V8, originals, thermal/vegetation/
exploratory persistence data and every volume remain unchanged.

The catalogue reuses the retained exact-AOI OSM context; no provider acquisition.
Run opt-in real acceptance with
`docker compose --profile integration run --rm --no-deps -e THERMA_REAL_URBAN_OBJECTS=1
-e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_urban_objects.py`.
Stable key `approved-urban-objects-v1-canonical` reuses the successful run; the
initial failed `approved-urban-objects-v1` attempt remains in history. Do not retry
that terminal key. Fresh isolated integration tests privacy/synthetic rejection
and skips real-source acceptance explicitly.

For browser acceptance use `THERMA_REAL_URBAN_OBJECTS_UI=1` with the documented
BASE_URL/Chromium variables and `npm --prefix apps/web run test:e2e --
urban-objects.spec.ts --workers=3`. The selected REAL AOI exposes mapped identities,
category filters, an accessible geometry/provenance table, source evidence,
snapshot/attribution and persistent limitations. TH-012 remains BLOCKED.

## Research context and dual-track continuation (TH-014)

Owner-authorized ADR0019 supersedes earlier statements that pending TH-012 scientific
review blocks all context engineering. Parent/S remain blocked; E is completed;
V NOT_PERFORMED. Build `api api-test integration web web-test`, then start only
`api web` with `docker compose up -d --no-deps --wait api web`. No migration or
source processing is needed. Preserve all existing credentials/records/volumes.

Read-only acceptance:
`docker compose --profile integration run --rm --no-deps -e THERMA_REAL_CONTEXT=1
-e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_spatial_context.py`.
Browser: documented BASE_URL/native Chromium variables,THERMA_REAL_CONTEXT_UI=1,
`npm --prefix apps/web run test:e2e -- spatial-context.spec.ts --workers=3`.
Fresh isolated integration checks privacy and synthetic metric fixtures; actual
geometry/provenance/release acceptance uses the retained approved sources above.

TH-015 uses the same build/start baseline with no migration. Read-only profile
acceptance uses THERMA_REAL_PROFILE=1 and check_heat_profile.py in the integration
service. Browser uses THERMA_REAL_PROFILE_UI=1 and heat-profile.spec.ts. Both reuse
all existing successful sources; no processing or ingestion is requested.

## Research heat diagnosis (TH-016)

Build `api api-test web web-test integration`; with zero active jobs start only
`api web` using `docker compose up -d --no-deps --wait api web`. No migration,
source processing or data acquisition is needed. Read-only real acceptance:
`docker compose --profile integration run --rm --no-deps -e THERMA_REAL_DIAGNOSIS=1
-e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_heat_diagnosis.py`.
Browser: documented BASE_URL/native Chromium variables, THERMA_REAL_DIAGNOSIS_UI=1,
`npm --prefix apps/web run test:e2e -- heat-diagnosis.spec.ts --workers=3`.
The selected-hotspot profile includes diagnosis, explicit unavailable model/paired
relationships, mapped co-occurrence and complete evidence. TH-012-S stays BLOCKED.

## Exposure indicators (TH-017)

Same API/web/integration build/start baseline; no migration or population import.
Read-only acceptance uses THERMA_REAL_EXPOSURE=1 and check_exposure.py. Browser uses
THERMA_REAL_EXPOSURE_UI=1 and exposure.spec.ts with the documented BASE_URL/Chromium
variables. Population conservation software is fixture-tested in science-worker-test;
actual population execution remains unavailable without a suitable licensed grid.

## TH-017 local population extension (2026-12-12)

The104-file preservation manifest includes original Python entrypoints/Dockerfiles.
They remain byte-identical. Additive `Dockerfile.population` and `population_main.py`
entrypoints extend the same existing worker/science API/tile containers through
`compose/human-exposure.yaml`; no new service, migration, configuration or volume.
Runtime uses the exact original public product's retained bytes, not another download.

The initial build reused already installed original base images under three retained
local aliases: `therma-human-exposure-base-worker:20261212`,
`therma-human-exposure-base-science-api:20261212`,
`therma-human-exposure-base-tiles:20261212`. To recreate those aliases on another
local installation, first build the three original services with `compose.yaml`
(and its existing public CA secret), then tag their images under those names.
Do not recreate running containers until jobs are idle. Preserve existing environment
and every volume. The extension build/start commands are:

```sh
docker compose -f compose.yaml -f compose/human-exposure.yaml build api web science-api science-worker tile-server
docker compose -f compose.yaml -f compose/human-exposure.yaml up -d --no-deps --wait api web science-api science-worker tile-server
```

Use this additive overlay when rebuilding affected Python services. The original
`compose.yaml` remains the shared baseline; a baseline-only rebuild of Python removes
the extension entrypoints. Base image aliases are local engineering artifacts, not
externally published images. Retain existing archived releases unchanged.

Retained-source operator staging must verify the exact catalogue6514 SHA256/byte size
and store it at the project-derived checksum key with `sha256` object metadata.
`POST /api/v1/ingestion/runs` with provider `POPULATION`, empty config and exact
approved REAL project/AOI submits the fixed product job. No URL/path/product override
or second provider download is available. Existing lease/cancellation/retry/storage/
science-API reproduction/atomic publication patterns apply. Population allocation1.1.0
uses EPSG6933 equal-area support; display COGs preserve the native3arc-second grid,
full-resolution count values and NoData. Nearest overviews/display are not analysis.

Population PNG tiles are for authorized local visualization. Public export routes
deny population values/assets while the product-specific CC BY/ODbL exception is
unresolved. Metadata-only research envelopes include attribution, source/date,
coverage/resolution, aggregation assumptions and restrictions; population map PNG/
print export controls are disabled. Packaging excludes runtime artifacts and known
restricted population raster names; no new release archive is created by this work.
