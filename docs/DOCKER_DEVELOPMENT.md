# Docker development contract

This package contains executable scaffold candidates, not completed application services. Web serves the synthetic HTML reference via nginx; API is Spring Boot Actuator only; Python services expose health only. Worker HTTP health is a placeholder, not a job consumer. Tile server is not yet TiTiler. No scientific output is generated. Docker was unavailable during authoring; image tags, ARM64 manifests, builds and runtime are unverified.

## Commands
Use Docker Desktop with Compose v2.20+ on Apple Silicon. Allocate approximately 22–24 GiB to Docker if available, and reduce worker memory/concurrency if host pressure occurs. No forced amd64 emulation. Inspect each image manifest and pin tested digests before completing TH-002. If PostGIS lacks native ARM64 support, build a native image from a supported PostgreSQL base and PostGIS packages; record the decision.

- `make config` validates Compose.
- `make infra` starts infrastructure only.
- `make start SERVICE=science-api` starts one service and its declared dependencies.
- `docker compose -f compose/science-api.yaml up -d --build science-api` is equivalent; explicit service name is mandatory because these entrypoints include the shared full graph.
- `make up` starts all runtime services; test profile remains disabled.
- `make test SERVICE=api` builds the test stage and runs tests without cache.
- `make test-all` builds all test stages; current web test is only a static file check.
- `make smoke` checks HTTP, PostGIS, Redis and worker liveness after startup.
- `make down` preserves volumes. Never use down -v without approval.

Host ports: web 3000, API 8080, science API 8000, tiles 8001, PostgreSQL 55432, Redis 56379, S3 8333. Worker 8002 is internal. Container DNS uses service names and container ports. All published ports bind loopback. Default credentials are local-only; S3 JSON credentials are fixed development fixtures, not automatically interpolated from .env. Do not use for shared or production deployment.

## Mandatory implementation gates
TH-001: preserve prototype and scaffold, validate dependency graph and Compose configuration; pin toolchain and create CI. TH-002: verify native manifests, build every runtime/test target, run individual and full-stack starts, implement authenticated S3 bucket initialization and signed put/get/delete round-trip, add SeaweedFS readiness check, replace API TCP check with HTTP readiness, add dependency-aware readiness and failure recovery, verify persistent volumes. Add a separate isolated integration project with ephemeral volumes and non-conflicting ports before destructive integration tests. Record exact commands and results. No task completion from scaffold health alone.

TH-003: replace nginx prototype with React/Vite multi-stage build and Vitest/Playwright tests; retain original prototype as reference. Configure same-origin reverse proxy for API and tiles. TH-008: replace worker placeholder with leased job consumer and heartbeat; test cancellation and restart. TH-009: install pinned ARM64-compatible GDAL/Rasterio stack and scientific fixtures. TH-010: replace tile placeholder with actual TiTiler and COG/MVT integration tests. Each subsequent task must extend service tests and run relevant integration checks. Never fake readiness or scientific results.

Use internal URLs postgres:5432, redis:6379, seaweedfs:8333, api:8080, science-api:8000, tile-server:8001. Implement application configuration and credentials wiring as part of the respective tasks; scaffold endpoints do not connect to dependencies yet.
