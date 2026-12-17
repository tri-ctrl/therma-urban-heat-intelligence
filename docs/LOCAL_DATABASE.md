# Local PostgreSQL/PostGIS

The existing local database and volume are reused. No duplicate database,
schema relocation, password reset or migration-history rewrite was performed.

| Setting | Local value |
| --- | --- |
| Database / maintenance database in pgAdmin | `therma` |
| Application username | `therma_app` |
| pgAdmin host / port | `127.0.0.1` / `55433` |
| Docker host / port | `postgres` / `5432` |
| New shared application schema | `therma` |
| Retained control schema and Flyway history | `control` / `control.flyway_schema_history` |
| Administrator and Flyway username | `therma` (retained) |
| Persistent Docker volume | `therma_postgres-data` |

Passwords exist only in the ignored local `.env` file, mode 0600.
Use `THERMA_APP_PASSWORD` with `THERMA_APP_USER` for pgAdmin; `POSTGRES_PASSWORD`
belongs to the retained administrative `POSTGRES_USER`. Do not paste secrets into
Git, documentation, screenshots or logs. The user's requested local application
password was configured privately. PostgreSQL 16.16 and PostGIS 3.7.0 are installed;
extensions are `postgis` and built-in `plpgsql`. No unnecessary extension is enabled.

Preferred port 55432 is occupied by unrelated `dragonfly-postgis`. This repository
keeps its working 55433 mapping without inspecting or modifying that database.
All published THERMA ports bind loopback. For pgAdmin inside another container,
`host.docker.internal:55433` reaches this host mapping on Docker Desktop.

Start or reconcile with `make database`. `database-init` creates only a missing
`therma` database, a missing restricted application role and the PostGIS extension.
It refuses elevated existing application roles and verifies password login.
The PostgreSQL container first probes the server through its maintenance database;
`database-init` then verifies the application database and PostGIS. This avoids a
readiness dependency cycle if the application database or extension is absent.
Starting `science-api` alone also triggers this idempotent bootstrap.
Existing passwords are never reset. An incompatible existing password fails
closed so the operator can use the existing credentials. New checkouts must fill
both blank password entries in a new ignored `.env` before Compose can run;
preserve existing values on an established database. CI creates random ephemeral
passwords without tracked defaults.

Spring Boot Flyway then validates and applies V1–V4 through the retained
administrator. History stays in `control`, including unchanged V1–V3 checksums.
V4 creates `therma`, an operational persistence marker and a separate pending AOI
proposal table. It grants runtime CRUD, sequence usage and schema usage, with no
schema creation or migration-history access. Existing control-plane objects remain
in `control`; future shared objects belong in `therma`. Spring JDBC and Python
use the application role; only Flyway uses administrative credentials. Python
executes no schema migrations. Alembic is not configured for these schemas.

Run database acceptance against the running stack:

```sh
docker compose --profile integration run --rm --no-deps --entrypoint python integration check_database.py
make smoke
make integration
```

`make integration` uses a fresh isolated project, verifies V1–V4 from scratch,
permissions, API/catalogue/job flows, dependency recovery and database/object
persistence across container recreation. It stops its containers and retains all
volumes. Database tests use rollback for their permission fixtures. Operational
persistence fixtures use Flyway-owned tables instead of granting runtime DDL.
Pre-change backup and preservation evidence are private under
`.artifacts/database-20261204`; no restore or destructive operation was performed.

The proposed Al Reem AOI is in `therma.aoi_proposal` with `review_status=PENDING`.
It is separate from active project AOIs and cannot authorize acquisition. See
[the proposal](study-areas/al-reem-proposal-v1/README.md) and ADR 0009.

The user approved this exact proposal on 2026-12-04. The original staging row
stays PENDING as a historical proposal. Flyway V5 adds separate
`therma.study_approval` and `therma.acquired_asset` tables; the current approval
links exact source, geometry hash, active REAL AOI version and approved study.
See ADR 0010 and `docs/study-areas/al-reem-proposal-v1/approval.json`.
No previous migration, database user, credential or persistent volume is replaced.
