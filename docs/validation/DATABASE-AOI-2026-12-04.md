# Authorized local database and scientific AOI preparation

Date: 2026-12-04 UTC. The user's explicit local provisioning authorization
supersedes the earlier database-permission stop. Scientific approval is still
required. No roadmap task is newly complete; TH-006 and TH-007 retain their real
asset acceptance criteria. Relevant decision: ADR 0009.

## Inspection and preservation

Read AGENTS.md, README.md, SESSION_STATE.md, TASK_STATUS.json, product/UI requirements,
architecture, science/data references, Docker development contract, Compose,
Makefile, Java/Python connection code and existing V1–V3 migration files.
No interrupted `in_progress` task or dependency-ready pending task existed.
Local `.agents/skills/*/SKILL.md` files and searched ancestor skill directories
were absent. Existing working-tree changes were retained, with no commit.

Commands included `git status --short`, `docker compose ps -a`,
`docker ps -a --format '{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'`,
`docker volume ls`, `lsof -nP -iTCP:55432 -sTCP:LISTEN`, and
`docker compose exec -T postgres psql -U therma -d therma` with `\du`, `\dn+`,
`pg_extension`, `pg_database` and `control.flyway_schema_history` queries.
Actual result: healthy PostgreSQL 16.16 / PostGIS 3.7.0, `therma` database and
superuser, `control` schema, unchanged successful V1–V3 migrations, existing
`therma_postgres-data` volume on 127.0.0.1:55433. Unrelated `dragonfly-postgis`
owns port 55432; its configuration, credentials, databases and volumes were not
accessed or changed. No database connectivity blocker was present for TH-006/007.

`docker compose exec -T postgres pg_dump -U therma -d therma --format=custom`
was streamed to private `.artifacts/database-20261204/before.dump`. Original
history/project/AOI digests were retained privately. After integration added
explicit SYNTHETIC fixtures, original rows were compared against read-only
`pg_restore --data-only --file=-` output and current `COPY ... TO STDOUT` data:
**all 944 original rows across 11 control tables remained byte-for-byte present**.
Results: `.artifacts/database-20261204/row-preservation.json`. Existing V1–V3
history digest is unchanged. No restore, database/table/volume deletion or
migration repair was performed.

## Implementation and actual checks

Preserved the existing administrator and password in ignored `.env`, added
`therma_app` with the privately requested password, and set mode 0600. New
Compose database password fields have no tracked password defaults. A credential
content scan over repository files, excluding ignored build/runtime artifacts,
found neither local database password. `git check-ignore .env` passed.
CI generates random ephemeral database passwords per job; CI itself was not run.

`database-init` idempotently creates a missing THERMA database/restricted login,
enables PostGIS and checks actual password authentication. Existing credentials
are never reset. PostgreSQL readiness uses its maintenance database so an absent
application database/extension cannot prevent bootstrap. API and science API
declare bootstrap dependencies. Flyway owns all DDL for both `control` and
`therma`; Python has no Alembic history. Flyway clean and baseline-on-migrate
are disabled and validation stays enabled. Runtime connections use `therma_app`;
Flyway retains the existing administrative role. A separate pending AOI table
cannot grant acquisition approval.

Actual commands and results (logs in `.artifacts/database-20261204`):

- `make config`: passed.
- `docker compose build postgres database-init api api-test science-api science-api-test science-worker science-worker-test tile-server tile-server-test integration`: passed, `build.log`.
- `docker compose build api api-test integration`: final migration/test sources built successfully; Java **10 tests passed**, `final-build.log`.
- `docker compose up -d --wait --wait-timeout 180`: all nine runtime services healthy; both initialization services exited successfully, `up.log`. Flyway applied V4, retaining V1–V3 records and bytes.
- `docker compose --profile test run --rm --no-deps --entrypoint python science-api-test -m pytest -q`: **24 passed**, `science-api-tests.log`.
- Same command with `science-worker-test`: **12 passed**, `science-worker-tests.log`.
- Same command with `tile-server-test`: **5 passed**, `tile-server-tests.log`. Existing Starlette/AnyIO deprecation warning does not affect results.
- `docker compose --profile integration run --rm --no-deps --entrypoint python integration check_database.py`: **4 passed**, `database-tests.log`. Checks actual password connectivity/PostGIS, 4326/32640 coordinates and area, transactional CRUD/rollback, restricted role/schema privileges, denied DDL and denied history read/write, single Flyway history and no Alembic table.
- `docker compose --profile integration run --rm --no-deps -e POSTGRES_HOST=host.docker.internal -e POSTGRES_PORT=55433 --entrypoint python integration check_database.py`: **4 passed through the published host port**, `host-connectivity.log`.
- `docker compose --profile integration run --rm --no-deps --entrypoint python integration check_workspace.py`: **3 passed**, `workspace-tests.log`.
- Same command with `check_catalogue.py`: **5 passed**, `catalogue-tests.log`.
- `docker compose exec -T science-api python -c 'import os; from therma_runtime import check_postgres; check_postgres(); print("Python connectivity:", os.environ["POSTGRES_USER"], os.environ["POSTGRES_HOST"], os.environ["POSTGRES_PORT"])'`: passed, reported `therma_app postgres 5432`.
- `make integration`: **passed**, isolated project `therma-it-127a677fa74f`, `isolated-integration.log`. Fresh V1–V4 and restricted role, database **4**, workspace **3**, catalogue **5**, job protocol **5**, job consumer **2** tests passed; PostgreSQL/Redis/storage outage/recovery and database/object persistence across force-recreation passed. Test containers stopped, all volumes retained. Detailed commands under `.artifacts/therma-it-127a677fa74f/commands.log`.
- `docker compose up -d --force-recreate --wait --wait-timeout 90 postgres`; `docker compose run --rm --no-deps database-init`; `docker compose restart api`; `docker compose up -d --no-recreate --wait --wait-timeout 90 api`: passed for the existing development volume, `local-persistence.log`. Bootstrap reused the existing role. Flyway validated existing history and reported version 4 up to date, with no new migration.
- Post-recreation `check_database.py`: **4 passed**, `post-recreate-tests.log`. Private `persistence-result.json` confirms the random operational marker and pending AOI survived, migrations remain 1–4 and active REAL AOIs remain **0**. Only this invocation's marker was removed afterward; the proposal and all original data remain.
- `docker compose up -d --wait --wait-timeout 120 science-api`: passed after adding its explicit bootstrap dependency, `independent-science-start.log`.
- Final `make integration` rerun after the readiness/dependency adjustment: **passed**, isolated project `therma-it-74f59e0324d3`, `final-isolated-integration.log`. Again database **4**, workspace **3**, catalogue **5**, job protocol **5**, consumer **2** tests passed, together with all dependency recovery and force-recreation persistence checks. All test containers stopped and every volume retained; exact commands/results under `.artifacts/therma-it-74f59e0324d3/commands.log`.
- `make check`: **6 repository tests passed**, task/Compose validation passed, `check.log`.
- `make smoke`: HTTP, authenticated PostGIS/Redis/storage and signed S3 round-trip with unsigned/tampered rejection passed, `smoke.log`.
- `git diff --check`, `python3 -m py_compile scripts/prepare_aoi_proposal.py tests/integration/check_database.py`, `bash -n infrastructure/postgres/provision.sh`, and `git diff --exit-code -- prototype/index.html infrastructure/seaweedfs/s3.json`: passed.

Installed extensions: built-in `plpgsql` 1.0 and `postgis` 3.7.0. Applied SQL migrations:

| Version | Script | Checksum | Result |
| --- | --- | --- | --- |
| 1 | V1__projects_and_aois.sql | -2112569208 | Preserved, successful |
| 2 | V2__dataset_catalogue.sql | -1918076433 | Preserved, successful |
| 3 | V3__durable_jobs.sql | -623048069 | Preserved, successful |
| 4 | V4__shared_schema_and_application_permissions.sql | 1773968814 | Applied, successful |

Flyway history remains in `control.flyway_schema_history`, with its schema-creation
markers preserved. No second Flyway or Alembic history exists. New shared schema
is `therma`; existing control-plane tables remain in `control`. Runtime role
cannot create objects in either schema or `public`, create roles or tamper with
history. Default table/sequence privileges apply to future Flyway-owned objects.

## Proposed geographic AOI and approval gate

A single identified Nominatim search returned named island/suburb/administrative
alternatives. Selected the actual **island multipolygon** rather than a search
bounding box or drawn approximation. Downloaded the official OSM API response
`https://api.openstreetmap.org/api/0.6/relation/4249069/full` with an identifying
THERMA user agent. The 258,396-byte raw snapshot contains relation 4249069 v15,
three closed coastline member ways and their versioned nodes. OSM copyright and
ODbL terms were checked against the primary copyright page. A second candidate
way was inspected but not used. No Landsat/Sentinel provider request or asset
download was performed; no provider credential error is claimed.

Actual command:

```sh
python3 scripts/prepare_aoi_proposal.py .artifacts/aoi-20261204/relation-4249069-full.osm docs/study-areas/al-reem-proposal-v1
python3 scripts/prepare_aoi_proposal.py docs/study-areas/al-reem-proposal-v1/source.osm docs/study-areas/al-reem-proposal-v1 --persist
```

Repeated preparation/persistence passed. The converter preserves original source
bytes, archive download timestamp and unmodified WGS84 longitude/latitude rings.
The draft's retrieval timestamp was corrected during preparation to preserve the
original download rather than a subsequent archive-copy time; geometry and source
hashes were unchanged. PostGIS reports valid, nonempty, counterclockwise rings,
three polygons and 1,330 coordinates. Bounding box (west,south,east,north):
`[54.3909532,24.4719971,54.4264172,24.5130073]`. WGS84 geodesic area:
**8.930274500 km²**; UTM40N area cross-check **8.938347982 km²**. No
repair, smoothing, simplification, buffer or invented coordinates were used.

Exact canonical geometry SHA-256:
`49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124`.
Raw source SHA-256 and component version/timestamp provenance live in GeoJSON
properties. License: ODbL 1.0; © OpenStreetMap contributors. This is a crowdsourced
coastline group with detached pieces, not an official government/cadastral
boundary or historical coastline reconstruction. Technical validity does not
establish scientific suitability or completeness.

[Proposal package](../study-areas/al-reem-proposal-v1/README.md) includes the exact
GeoJSON, complete boundary CSV, source snapshot, validation JSON and north-up
SVG/PNG map. Native Chromium rendered the source SVG and the PNG was visually
reviewed. Initial direct-SVG screenshot stalled; rendering the same SVG inside
an HTML document succeeded. No product UI/browser suite was rerun because no
frontend behavior changed.

The proposal is persisted in `therma.aoi_proposal`, key
`al-reem-island-osm-4249069`, version 1, review PENDING. It remains separate from
active `control.aoi`: actual active REAL AOI count **0**. No synthetic geometry
was promoted. Requested approval covers the exact three-component 8.930 km²
boundary and the proposed June–September 2023–2026 study window. The existing
AGENTS.md rule to stop for unresolved scientific approval still applies.
After explicit approval, select/version an active REAL AOI and continue TH-006
with one actual authorized UAE Landsat L2SP scene and verified original/QA
manifest, then TH-007 optical/vector adapters. All later tasks depend on these
blocked tasks; no independent pending task can proceed now.
