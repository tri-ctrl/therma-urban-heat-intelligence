# Toolchain and compatibility plan

The shared baseline is `compose.yaml` and `Makefile`. Retain the scaffold paths
`apps/api`, `services/science-api`, `services/science-worker`, and
`services/tile-server`; do not create competing services from legacy layout notes.

| Component | Baseline / implementation gate |
| --- | --- |
| Control plane | Temurin Java builder 21.0.12.1 / runtime 21.0.13.1, Maven 3.9, Spring Boot 3.5.16; digest-pinned images |
| Scientific services | Python 3.12; initial FastAPI 0.115.12, Uvicorn 0.34.2, HTTPX 0.28.1, pytest 8.3.5 |
| Database | PostgreSQL 16.16, PostGIS 3.7 PGDG package; native ARM64 build (ADR 0003) |
| Storage / cache | SeaweedFS 3.85, Redis 7.4; private authenticated local storage |
| Frontend | React 19.3.1, TypeScript 7.0.2, Vite 8.4.1, Vitest 5.1.2, Playwright 1.65.2; exact npm lockfile |
| Geospatial | MapLibre in TH-004; pinned GDAL/Rasterio in TH-009, TiTiler in TH-010 |
| Tests | Python standard-library unittest for repository tools; pytest, JUnit; Vitest and Playwright in TH-003 |
| Runtime | Docker Desktop and Compose >=2.24.4 on native Linux ARM64; no amd64 emulation |

TH-002 must inspect manifests, pin tested image digests, build all targets and
record actual runtime versions. Planned versions are not evidence of compatibility.
TH-003 includes an npm lockfile and builds with `npm ci`. TH-004 generates the
OpenAPI document and TypeScript client for implemented canonical endpoints; planned
routes in `API_CONTRACT.md` are not represented as functioning endpoints today.
Each later scientific dependency requires version and domain tests before use.

Local repository checks require Python >=3.9 and no third-party packages:
`python3 -m unittest discover -s tests -v`, `python3 scripts/check_status.py`,
and `make config`. Use `scripts/update_state.py TASK STATUS --summary TEXT
--evidence 'exact command: actual result'` to append history. Changes to task JSON
and session Markdown each use atomic replacement; if interrupted between files,
reconcile from the authoritative task JSON. Keep one task writer at a time.

CI contains local checks and native ARM64/AMD64 container test builds. No workflow
has been executed remotely during local development. CI does not publish images
or deploy. The four referenced `.agents/skills/*/SKILL.md` files are absent from
this checkout and inspected ancestor directories; use the supplied specifications
until the original skill files are restored. No replacement skill was invented.
