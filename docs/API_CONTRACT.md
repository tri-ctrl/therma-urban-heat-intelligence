# Canonical API contract — 2.0
Base /api/v1; UUIDs, UTC ISO timestamps, RFC 9457 errors, project-scoped authorization, cursor pagination. Async POST returns 202 with jobId; idempotency key scoped to project and request hash. This contract supersedes alternate endpoint naming in retained architecture notes.

| Method | Path | Purpose |
|---|---|---|
| POST | /projects | Create project |
| POST | /projects/{id}/aois | Version AOI |
| POST | /datasets/upload | Initiate upload |
| POST | /datasets/{id}/finalize | Validate upload |
| POST | /datasets/discover | Discover approved sources |
| GET | /datasets | Catalog |
| POST | /analysis/runs | Execute versioned algorithm |
| GET | /jobs/{id} | Job state |
| GET | /jobs/{id}/events | SSE progress |
| POST | /jobs/{id}/cancel | Cancel |
| GET | /hotspots | Query by project/run/AOI |
| POST | /context/analyze | Context for geometry and buffers |
| GET | /hotspots/{id}/diagnosis | Potential drivers |
| GET | /hotspots/{id}/exposure | Exposure proxies |
| GET | /hotspots/{id}/recommendations | Candidate actions |
| POST | /scenarios | Version scenario |
| POST | /scenarios/{id}/simulate | Screening run |
| POST | /priorities/evaluate | MCDA |
| POST | /impact/evaluate | BACI/DiD |
| GET | /evidence/{id} | Lineage and review |
| GET | /runs/{id}/manifest | Reproducibility |
| GET | /tiles/vector/{z}/{x}/{y} | Scoped MVT |
| GET | /tiles/raster/{z}/{x}/{y} | Scoped COG tile |
| POST | /reports | Evidence export |

Generate OpenAPI and typed clients in TH-001/TH-004; evolve contracts with tests. Never expose arbitrary storage paths or URLs. Intelligence response: question, hotspotId, dataMode (REAL/SYNTHETIC), summary, findings[{type,title,value,unit,evidenceIds,missingReason}], confidence{status}, limitations[], suggestedActions[], reviewStatus. Each finding carries OBSERVED/ASSOCIATED/MODELLED/SYNTHETIC; validation status separate. Null for unavailable values. Geometry WGS84 at API boundary; metric calculations in projected CRS. See architecture reference for durable job and data model.
