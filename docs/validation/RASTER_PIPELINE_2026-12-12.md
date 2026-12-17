# Raster pipeline investigation — one bounds trial rejected and reverted

R0–R6, 2026-12-12. The dominant measured delay is concurrent request scheduling: browser origin queues delay essential analysis/vector requests, and the Java API waits for its bounded raster render slots. Isolated raster requests, SQL execution and the small COG transfer are substantially faster. No single slow raster computation or storage operation explains the seconds of hydration latency. One conservative source-bounds trial reduced requests but failed overall acceptance; all trial source changes and deployment were restored. No runtime optimization remains. The rejected 16 MiB cache was never reintroduced.

Evidence: `.artifacts/raster-pipeline-2026-12-12/`, especially `analysis.json`, `outcome.json`, `commands.json`, original per-round JSON/logs, diagnostic JSONL, query plans, restoration and preservation records. ADR0047 records this trial; ADR0046 and P0–P6 remain historical and unchanged.

**Controlled scope and measurement.** Reused the authorized REAL Al Reem project `1bdc93b0-c696-5843-8a44-a30d7af9987b`, AOI version `6862c7ae-8381-586d-9c82-f9b828eeca1c`, original 1440×1000 extent and z14 raster requests. The selected LST run is `0d241db1-db4f-46e6-ae52-c8e07a8f445c`, acquired 2023-06-20T06:45:53.828981Z; selected optical date remains 2023-09-30. Vector requests remain at their original z12. Exact project/run/coordinate identities were matched across transport probes. Direct tile calls retained service identity and publication checks after planner authorization; S3 probes used existing signed access. No private object was made public.

Reused the existing benchmark and hydration endpoint: select AOI, obtain the selected hotspot profile containing the selected thermal date, then wait for selected-tile MapLibre idle. Shell/login/project loading stay separate. Both acceptance runs use three API-cold rounds, three concurrent fresh authenticated sessions each, with sequential suites and separate output paths. API-cold does **not** mean flushed OS/storage caches. Separate fresh-process and warm COG probes identify those conditions explicitly. Twelve additional diagnostic browser sessions measured the instrumented path; they are not substituted for the clean acceptance baseline.

**Measured pipeline breakdown.** Values below are medians in ms unless specified. Cohorts and nested spans differ; these rows must not be added together.

| Stage | Measurement | Evidence/cohort |
| --- | ---: | --- |
| Browser raster queue/stall | 1232.96 | Instrumented original path, 144 requests |
| Browser vector queue/stall | 2564.42 | Same nine sessions |
| Browser selected-analysis queue/stall | 2372.02 | Same nine sessions |
| Browser raster server wait / transfer | 1080.40 / 0.66 | Same 144 requests |
| Nginx upstream connect / headers / complete | 0.00 / 1050.00 / 1050.00 | Same 144 raster requests |
| API membership/publication scope | 3.59 | Separate 48-request, three-session API probe |
| API render-slot wait | 371.80 | Same API probe; existing eight slots unchanged |
| API algorithm metadata / tile HTTP headers / body read | 1.91 / 360.31 / 0.51 | Same API probe |
| Tile-service complete request | 310.80 | Original instrumented 144-request cohort; mean 394.04 |
| Tile database fresh connection / client execute | 55.15 / 19.64 | Includes transport/scheduling; no tile DB pool |
| Publication SQL execution | **0.036** | One `EXPLAIN ANALYZE`, indexed asset access, 11 shared hits, zero reads |
| AWS session construction / COG open | 17.25 / 3.70 | Original loaded tile cohort |
| Nonempty COG read, decode, warp and resampling | 65.62 wall / 15.53 thread CPU | 72 rendered tiles; these GDAL operations are grouped |
| Nonempty tile endpoint / PNG encoding | 138.66 / 23.28 | 72 rendered tiles; encoding is nested |
| Outside-bounds endpoint / complete service request | 4.73 / 243.73 | 72 transparent responses; still incur authorization/dependencies |
| Dependency dispatch/validation/response residual | 115.29 | Request time minus non-overlapping measured spans; **not pure queue time** |
| Signed storage HEAD / range round trip | 7.68 / 8.40 | Three isolated probes, separate from actual GDAL calls |

The actual path is MapLibre → Nginx `/api/` → Spring JWT/project/publication checks → bounded tile-controller slots → private tile service → fresh Postgres publication lookup → GDAL COG access/rendering. PostGIS provides publication metadata here, not raster pixel computation. GIS vector tiles instead use the Java GIS/PostGIS path. Warm COG opens need not contact storage: actual GDAL counters recorded one GET/7,652 bytes on the fresh-process read and zero methods on subsequent warm reads. The zero cache configuration flag alone was insufficient evidence of repeated storage reads.

The retained COG is 37×47 float32, EPSG:32640, 100 m cells, NaN NoData, DEFLATE, 256×256 blocks, with overview factors 2/4/9. z14 requests render at approximately 9.55 projected metres per display pixel; this does not increase native scientific resolution. No inefficient overview choice was demonstrated. GDAL-internal overview selection, inflate and reprojection CPU were not independently timed beyond the grouped read span. Actual GDAL range offsets were not captured: raw packet access returned `PermissionError: [Errno 1] Operation not permitted`. Separate signed probes requested `bytes=0-16383` and received206, `bytes 0-7651/7652`; these are **not** presented as captured GDAL request headers. No verbose credential-bearing HTTP logging was enabled.

Transport microbenchmarks used the same four tile identities, two repetitions each: authorized Nginx/API path73.89 ms, direct authorized API78.75 ms, direct authenticated tile service44.23 ms. These sequential timings isolate service costs and are not interchangeable with concurrent browser latency. Nginx's144 raster requests used54 distinct client connections; all had earlier requests on those connections. Browser raster timing reported no new connection setup. Initiation produced16 raster requests followed by vector/feature/profile work; there were no duplicate API requests.

Runtime sampling found tile CPU peaking 122.23% and API405.35%, with low sampled SeaweedFS CPU (maximum 4.56%). Other host containers were active; a separate snapshot summed 431.37% CPU outside THERMA on the 10-vCPU Docker host. Host free-memory reporting was 43–47%; existing swap use was 1.215 GB. These observations establish uncontrolled shared-host variation, not its causal share in any particular slow session. Limits, pools and timeouts were unchanged. Hikari acquisition was not separately instrumented; its cost is included within the short API scope/metadata intervals. JWT/filter/Tomcat dispatch and GDAL internal substeps remain unresolved individually.

**Ranked findings and selected trial.**

| Rank | Confirmed contribution | Expected benefit / complexity / risk |
| --- | --- | --- |
| 1 | Seconds of browser origin waiting delay essential vectors/profile | Fewer unnecessary initial requests could reduce waiting; small API/UI contract change; footprint correctness requires verification |
| 2 | API raster-slot waiting, median 372 ms | Lower admitted work could help; increasing slots/pools would conceal contention and was excluded |
| 3 | Tile dependency/connection/dispatch work on every tile, including transparent ones | Repeated metadata checks have authorization/publication purpose; removal or caching needs separate evidence and security analysis |
| 4 | Nonempty raster read/rendering under concurrency | Tens of ms of CPU; wall time grows under scheduling. No isolated encoding/reprojection change justified |
| 5 | Storage and SQL execution | Tiny object, warm zero-read behavior and fast SQL; low expected benefit from storage/query tuning |

One trial supplied optional conservative LST source bounds from existing published 100 m cell geometries, expanded 100 m before WGS84 transformation. All five envelopes contained their complete native COG footprints. MapLibre omitted seven of16 initial raster tiles; every omitted tile was proven fully transparent. Native pixels, masks, dates and rendering were unchanged. The layer query gained an extent aggregate: one sampled plan increased 10.121→66.419 ms; this does not establish that it caused the tail regression. Missing geometry had a null/reason fallback to existing unbounded source selection.

**Matched acceptance results — clean original source versus trial.** The earlier P0–P6 baseline (median 4869.879 ms) was reused as context, not as this trial's comparator.

| Full hydration | Contemporary baseline, 9 | Bounds trial,9 | Change |
| --- | ---: | ---: | ---: |
| Minimum | 3572.560 ms | 3334.652 ms | 6.66% lower |
| Median | 4055.138 ms | 3663.529 ms | 9.66% lower |
| Mean | 4122.069 ms | 4113.457 ms | 0.21% lower |
| Maximum | 4860.146 ms | 5447.223 ms | **12.08% higher** |
| Sessions≤3000 ms | 0/9 | 0/9 | Target unmet |
| API/network/runtime/console errors; duplicate API calls | 0 | 0 | Preserved |
| Raster requests / all API requests per session | 16 / 29 | 9 / 22 | Only transparent requests removed |

Vector queue median 2332.35→1850.76 ms; selected-analysis queue2022.64→1434.57 ms. All-raster queue median 1051.09→0.25 ms is affected by removing seven request identities and must not be treated as a matched per-request speedup. For the **same 81 retained raster requests**, queue median 0.23→0.25 ms, mean 451.58→472.21 ms; server-wait median 1068.58→1415.65 ms; transfer0.56→0.85 ms. Trial round medians were 3513.12,3631.26 and5437.76 ms versus baseline4515.89,3804.33 and3885.00 ms. The small variable sample does not establish a reliable overall speedup.

After-trial sequential direct-path medians were 61.28/47.77/32.75 ms for Nginx/API/tile service respectively. Fresh diagnostic-process COG-open and grouped-read medians were 1.32/3.60 ms; client DB connection7.72 ms, execute1.93 ms, encode4.03 ms. These isolated probes do not measure loaded capacity. PNG bytes matched before/after for every repetition of all four matched coordinates, including nonempty and transparent samples.

**Correctness, regressions and decision.** API build/tests 44/44; frontend TypeScript/Vite build and 63/63 tests; new read-only five-publication bounds/scope/transparent-tile check 1/1; existing retained LST tile/privacy 2/2 and vegetation/privacy 2/2; both clean nine-session browser suites PASS. Existing scientific tile checks cover source values, null reasons, masks, PNG alpha, MVT and scoped access. Original successful publication/job IDs were reused; no scientific jobs were created. Concept B screenshots were visually compared. Thirty unique canonical screenshot paths are indexed, with every checksum verified against its retained original.

**Rejected and reverted.** Median improvement alone cannot justify an unchanged mean and worse tail. Restored exact pre-trial bytes of `TileController.java`, `WorkspaceMap.tsx`, `openapi.json` and generated types; retained the trial-only test in artifacts and removed it from runtime source. Only API/web were rebuilt/recreated for the trial/restoration. Temporary tile/Nginx instrumentation was removed; the final API class has no diagnostic/trial fields, deployed web asset names match the clean original baseline, tile source matches original SHA256 `f298955161206e2ed4e7b6aad11c5b8e85799e3792b39c5a0ba50974ad5a55b4`, and Nginx configuration equals its original bytes. Reuse the passing clean original baseline after exact restoration; no third acceptance run or second optimization loop.

**Final preservation and continuation.** All104 protected hashes match their retained originals, including both archives, configuration, credentials, migrations and scientific code. All nine services are healthy/running at http://127.0.0.1:3001; zero active jobs. Data, proposals, approved identity, volumes and private access were preserved. TH-012-E COMPLETED; TH-012-S BLOCKED; TH-012-V NOT_PERFORMED; comparability policy DRAFT; release denial unchanged. No commit or publication.

Lasting changes: this report, ADR0047, `docs/CONTINUATION.md`, `SESSION_STATE.md`, `docs/TASK_STATUS.json`, and local evidence artifacts. Existing uncommitted work is retained. No runtime source change remains.

The≤3 s target remains unmet. Browser/API scheduling and shared-host variability remain limitations; this investigation does not isolate a further safe optimization or prove that COG storage is slow. The current tracker has no pending dependency-ready engineering task after completed TH-029–032. Its remaining unresolved roadmap gate is existing TH-012-S, which stays BLOCKED until the required qualified evidence/review is available. Do not create/start TH-033 or resume science. STOP after this bounded investigation; any further performance work requires a separate owner request.
