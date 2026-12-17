# High-level architecture and detailed engineering design
## Architecture decision
Use a modular monolith for control plane, separate Python compute workers and a tile service. Avoid Kafka, Kubernetes and Airflow until measured demand warrants them. Local Docker Compose first; ARM64 images must be tested. Java 21 / Spring Boot 3.x supported patch, Python 3.12 / FastAPI, React / TypeScript / Vite / MapLibre GL, PostgreSQL 16 + PostGIS, Redis for bounded cache, S3-compatible storage (SeaweedFS or local filesystem adapter). Pin versions after compatibility tests. Flyway owns both control and shared therma schemas through the preserved control.flyway_schema_history (ADR 0009). Alembic must not manage either schema; a future separately owned schema requires an explicit ownership decision. Python workers do not mutate control tables directly.

```mermaid
flowchart LR
 U[React map and workbench] --> G[Spring API and RBAC]
 U --> T[TiTiler and MVT endpoints]
 G --> P[(PostGIS control and spatial)]
 G --> Q[Durable job table and outbox]
 Q --> W[Python worker]
 W --> D[Provider adapters and QA]
 D --> S[(Immutable object storage)]
 W --> S
 W --> G
 T --> S
 T --> P
 G --> R[Redis cache]
```

## Repository layout
`apps/web`, `services/api`, `services/science`, `services/tiles`, `packages/contracts`, `infra/compose`, `config`, `tests/fixtures`, `docs/adr`, `scripts`. Use OpenAPI-generated TypeScript clients. Domain modules: projects, catalog, ingestion, jobs, analysis, scenarios, review, reports, identity. Python modules: adapters, grids, quality, metrics, exposure, scenarios, validation, publishing. Each algorithm exposes `validate(config, inputs)`, `estimate_resources`, `run(context)`, `summarize` and declares units, version, required inputs and valid domain.

## Data model
All IDs UUID; timestamps UTC; geometry SRID 4326 at API boundary, projected metric CRS for area/distance (UTM 40N for Abu Dhabi, configurable). Never use Web Mercator for area. Tables: project(id,name,owner,settings); aoi(id,project_id,version,geom,crs); source(id,adapter,license,credential_ref,enabled); dataset(id,source_id,version,semantic_type,units,license,access_class); asset(id,dataset_id,uri,sha256,acquired_at,footprint,native_resolution,qa_json); job(id,project_id,type,state,attempt,lease_until,progress,error_code,idempotency_key); run(id,aoi_id,algorithm,version,config_json,input_manifest_hash,git_sha,state); artifact(id,run_id,kind,uri,sha256,metadata); grid_metric(run_id,cell_id,geom,metric,value,unit,valid_fraction,uncertainty); scenario(id,baseline_run_id,version,parameters); review(id,run_id,reviewer,decision,notes); audit_event(actor,action,resource_id,time,details). Foreign keys, unique version keys, GiST geometry indexes, B-tree project/time indexes. Partition metrics only after profiling. Raster pixels stay in COGs, not rows. Enforce project scope on all queries and signed URLs.

## API contracts
Base `/api/v1`; JSON, RFC 9457 errors, cursor pagination, ISO timestamps. POST /projects; POST /projects/{id}/aois; POST /sources/{id}/discover; POST /datasets/import (presigned upload then finalize); GET /datasets/{id}/quality; POST /runs; GET /jobs/{id}; POST /jobs/{id}/cancel; GET /runs/{id}/manifest; GET /runs/{id}/metrics; POST /scenarios; POST /runs/{id}/reviews; POST /reports; GET /tiles/{run}/{layer}/{z}/{x}/{y}. GET /jobs/{id}/events SSE with reconnect and polling fallback. POST returns 202 and job ID for async work. Idempotency key scoped to project and canonical request hash; reject same key with different payload. Run request includes aoiVersionId, algorithmId, algorithmVersion, assetIds, config, outputGrid. Result includes status, coverage, units, warnings, artifact IDs and manifest. No arbitrary file paths or URL passthrough.

## Execution and reliability
Job state QUEUED → RUNNING → VALIDATING → SUCCEEDED or FAILED/CANCELLED. Lease acquisition via transactional SELECT FOR UPDATE SKIP LOCKED; heartbeat 30 s, lease 120 s; bounded retries (3 transient attempts, exponential jitter), no retry on invalid data. Worker stages outputs under run/attempt prefix, verifies checksums then commits manifest atomically via API; stale leases cannot publish. Cancellation cooperative at window boundaries. Cache key includes algorithm version, grid, input hashes and canonical config. Separate download and compute quotas. Stream COG range reads, process 512×512 windows with halos, use float32 outputs and float64 accumulators, bounded worker threads; avoid full-scene arrays. Generate overviews and validate COG layout. MVT uses ST_AsMVTGeom and zoom-dependent simplification; clip to tile bounds; preserve stable IDs. Offline mode uses cached approved assets and a licensed local basemap.

## Security and operations
OIDC with local development identity provider, production federation subject to sponsor; analyst/planner/reviewer/admin roles and project-level checks. TLS, signed short-lived object URLs, private buckets, upload limits and decompression quotas, archive traversal checks, GDAL driver allowlist, isolate untrusted file processing; block SSRF including redirects/private IPs unless explicitly approved connector. Audit changes and exports; redact credentials. No individual tracking or sensitive facility details in public reports. OpenTelemetry traces, structured logs, queue age, memory, tile latency, coverage and failures. Daily metadata backup and object manifest, restore test; proposed pilot RPO 24 h/RTO 4 h. Use UAE-approved hosting and classification review before government data ingestion. CI: lint, unit, integration with PostGIS, contract, Playwright, dependency and secret scan; ARM64 smoke test. Production deployment is a separate approval gate.
