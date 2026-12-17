# Targeted performance iteration — final result: trial reverted

P1–P6 completed, 2026-12-12. P0 was reused. Command execution worked directly. Exactly one runtime optimization candidate was implemented, tested and measured, then reverted because overall improvement was not established. No runtime optimization remains. The application is running at http://127.0.0.1:3001 with all nine services healthy and zero active jobs. No TH-033, science, commit or publication.

| Full workspace hydration | Baseline (9 sessions) | Cache trial (9 sessions) | Observed change |
| --- | ---: | ---: | ---: |
| Median | 4869.879 ms | 4561.143 ms | 6.3397% lower |
| Mean | 4817.159 ms | 5122.634 ms | 6.3414% higher |
| Minimum | 3603.776 ms | 4272.466 ms | 18.5553% higher |
| Maximum | 6099.661 ms | 6465.478 ms | 5.9973% higher |
| Sessions <=3000 ms | 0/9 | 0/9 | Target unmet |
| API errors | 0 | 0 | Preserved |

The full-hydration endpoint is unchanged: selected retained AOI through the selected hotspot profile containing the selected source date, then MapLibre selected-tile idle. Shell, sign-in and project loading remain separate metrics. Each run uses three API-cold rounds and three concurrent fresh authenticated Chrome sessions per round. No completion assertion or request/layer requirement was removed. Browser runs were sequential with distinct round/trace output directories.

Confirmed bottleneck: raster request duration and same-origin HTTP/1.1 queuing. Before → trial median browser duration/queue/server-wait: raster 1863.232/991.274/1031.992 → 2316.678/1294.038/1086.447 ms; vector 2530.872/2397.730/81.080 → 2698.534/2498.288/122.599 ms; selected analysis 2344.780/1954.700/485.742 → 2821.507/1838.168/935.877 ms. Every session made 29 API requests with no exact or overlapping duplicates. Snapshot median duration was 858.878 → 653.438 ms. Queuing remains substantial; the cache experiment does not establish object reads as the isolated cause.

Trial: enable a bounded 16 MiB GDAL process byte-range cache for existing immutable project/content-hash COG paths. Preserve every authorization/publication check, HTTP no-store, native data/QA/null semantics, display palette, timeouts and concurrency. Only tile-server was rebuilt/recreated. Median reduction alone is insufficient given worse mean, tail and raster latency; the small variable local sample does not demonstrate reliable overall improvement or causality. ADR0046 records rejection and exact restoration. No second optimization or benchmark loop was started.

Regression results: tile build/unit 8/8 PASS; retained LST tiles/privacy 2/2 PASS; retained vegetation/privacy 2/2 PASS; original successful job/run IDs reused. Both nine-session browser benchmarks PASS with zero API/network/runtime/console errors. The original source was restored byte-for-byte, rebuilt with `docker compose build tile-server` (exit 0), then started with `docker compose up -d --no-deps --wait tile-server` (exit 0) after another zero-active-job check. Reuse the original nine-session baseline for the restored source; no post-restore benchmark or repeated unaffected frontend build/test. Deployed `/app/main.py` equals the original source SHA256 `f298955161206e2ed4e7b6aad11c5b8e85799e3792b39c5a0ba50974ad5a55b4`.

Final preservation: all 104 protected files equal their retained original hashes, including both archives, configuration, credentials, migrations and scientific sources. Data/volumes and approved study identity were not altered. `preservation-final.json` records the exact results. E COMPLETED, S BLOCKED, V NOT_PERFORMED, comparability DRAFT and restricted-release gates remain unchanged.

Screenshots: 18 unique canonical original benchmark PNG paths indexed in `screenshot-index.json`; every checksum reverified against its retained original. Paired before/after round-1/session-1 captures visually inspected: Concept B, selected geography, observations, profile and scientific labels preserved. Candidate runtime/preservation snapshots are retained separately. The first strict preservation assertion exited 1 solely for the intentionally modified tile source; the exact delta was verified against the original hash and the source was subsequently restored. Final preservation passes 104/104.

Files changed during the resumed iteration: `services/tile-server/main.py` was trialled and restored exactly; lasting updates are this validation file, `docs/CONTINUATION.md`, `SESSION_STATE.md`, `docs/TASK_STATUS.json` and new `docs/adr/0046-bounded-immutable-cog-range-cache.md`, plus local evidence artifacts. Prepared benchmark scripts/instrumentation and all earlier user changes were preserved.

Evidence directory: `.artifacts/performance-2026-12-12/`. `outcome.json` includes means and round medians; `comparison.json` and each run's `analysis.json`/`waterfalls.html` preserve diagnostic detail. Build/regression/start logs, per-round JSON/logs/traces, candidate snapshots, final runtime/source fingerprints and original PNGs are retained.

Remaining blocker: the <=3 s target is unmet, with no demonstrated overall optimization benefit. Recommended next action, only in future authorized work: measure raster database, private object-read, rendering and capacity-queue costs separately, together with origin request scheduling, before selecting another bounded change. STOP for this iteration.

---

The following preparation and per-stage notes are historical; the final result above is authoritative.

# Targeted GIS performance iteration — 2026-12-12

Scope: one owner-authorized bounded performance iteration. Completed TH-029–032 and subsequent Concept B corrections remain completed; no new roadmap task.

P0 complete. Repository and persisted evidence recovered; nine production services healthy at http://127.0.0.1:3001. Existing uncommitted changes retained. Before fingerprints for 104 protected files, including both release archives, are in `.artifacts/performance-2026-12-12/protected-files-before.json`; initial working-tree status is retained there separately. Local `.agents` skills are absent.

P1 awaiting command access. The existing benchmark remains three API-cold rounds, three concurrent fresh authenticated Chrome sessions each, using the retained authorized REAL Al Reem project/AOI. Original shell/sign-in/inventory/profile/full-selected-tile measurements and completion assertions remain intact. Added sanitized request timing, exact-request identity, authentication/project/map timing and JavaScript diagnostics; no tokens, headers, cookies, identity query strings or signed URLs are retained. Screenshots occur after the measured hydration endpoint. `npm --prefix apps/web run test:e2e -- gis-cold.spec.ts --project=desktop --list`: PASS (one opt-in benchmark discovered).

The baseline command `THERMA_GIS_COLD=1 THERMA_GIS_COLD_OUTPUT="$PWD/.artifacts/performance-2026-12-12/before" PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' python3 scripts/accept_gis_cold.py > .artifacts/performance-2026-12-12/before.log 2>&1` stopped at the read-only active-job check because Docker socket access was denied. Escalated execution and a narrower read-only check returned `approval request failed`. No API restart, browser benchmark or deployment occurred. No current baseline, root cause, optimization benefit or target attainment is claimed.

Historical TH-032 results are context only: shell 994.21–1487.04 ms; full hydration 3891.04–6266.15 ms (median 5932.12 ms), nine sessions, zero API errors. They are not a matched baseline for this iteration.

Prepared analysis: `.artifacts/performance-2026-12-12/analyze.py` emits exact URL/method duplicate counts, overlapping duplicate pairs, endpoint timing summaries and sanitized HTML waterfalls from the extended benchmark. It has no runtime role.

No runtime optimization selected, source deployment, dependency, schema, migration, scientific algorithm, configuration, credential, dataset, proposal or volume change. TH-012-E COMPLETED; TH-012-S BLOCKED; TH-012-V NOT_PERFORMED; comparability DRAFT; restricted-release gates retained. P2–P6 remain pending until profiling is available. Next action is recorded in `docs/CONTINUATION.md`.

## 2026-12-12T12:50:02.816432+00:00 — P1 complete

COMPLETED: exact prepared baseline command exit 0; three API-cold rounds, nine fresh authenticated sessions. Full hydration 3603.776–6099.661 ms, median 4869.879 ms; zero API/runtime/console errors. Existing full-hydration definition and assertions retained. Analysis command exit 0; sanitized waterfalls saved.

Commands: exact baseline command recorded above (exit 0); `python3 .artifacts/performance-2026-12-12/analyze.py before` (exit 0). Evidence: `before/cold-summary.json`, `before/analysis.json`, `before/waterfalls.html`, unique round/session PNGs and traces.

Next: P2: identify the measured critical path from before/analysis.json and waterfalls; inspect only implicated source, then choose one bounded optimization.

## 2026-12-12T12:51:13.977390+00:00 — P2 complete

COMPLETED: all nine sessions have 29 API requests, no exact/concurrent duplicates and no API/network/runtime/console errors. 144 raster requests: median browser duration 1863.23 ms, queue 991.27 ms, server wait 1031.99 ms. Vector median queue 2397.73 ms; study/analysis median queue 1954.70 ms versus server wait 485.74 ms. Raster serving is the measured bottleneck; HTTP/1.1 origin queues delay profile/vector work. Tile environment explicitly disables the GDAL immutable S3 byte-range cache, reopening identical hash-addressed COGs per tile. Select one bounded change: enable a 16 MiB process byte-range cache, preserving fresh authorization/publication checks and HTTP no-store. No claim yet that storage reads alone explain server time.

Evidence: `before/analysis.json`, `before/waterfalls.html`; existing tile-controller, tile-service and map raster-source paths inspected only. Authentication/project/shell work is measured separately and is outside full-hydration timing. No frontend or scientific change selected.

Next: P3: change only services/tile-server/main.py GDAL byte-range cache bound; record ADR; then P4 affected tile tests, image build and read-only retained-data regression before unchanged nine-session post benchmark.

## P3 complete — implementation

`services/tile-server/main.py`: enable a 16 MiB GDAL process byte-range cache (previously zero); retain per-request identity/publication checks and all display semantics. Decision: ADR0046. No deployment or measured benefit claimed yet. Checkpoint command: existing `checkpoint.py P3` (exit 0); atomic task/session/continuation updates.

## P4 complete — affected regressions and deployment

All commands exit 0:

- `docker compose build tile-server tile-server-test`: 8/8 tests PASS, existing deprecation/non-georeferenced synthetic-fixture warnings only (`tile-build.log`).
- Read-only active-job SQL returned 0; both `approved-lst-display-cog-v1` and `approved-vegetation-a03-v1` were verified SUCCEEDED before existing real-data tests. No source job created or rerun.
- `docker compose up -d --no-deps --wait tile-server`: only tile-server recreated, healthy (`tile-start.log`).
- `docker compose --profile integration run --rm --no-deps -e THERMA_REAL_TILES=1 -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_tiles.py`: 2/2 PASS, 2.003 s (`tiles-regression.log`); retained run `9a3eb735-150b-4eeb-b19a-a2949d63266b`.
- `docker compose --profile integration run --rm --no-deps -e THERMA_REAL_VEGETATION=1 -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_vegetation.py`: 2/2 PASS, 1.061 s (`vegetation-regression.log`); retained run `3108ed3c-64b2-44ed-9ba6-ba0f1b7f70de`.

Checks cover exact existing grid values/null reasons, source/mask integrity, PNG alpha, decoded MVT, scope/RBAC, private responses, invalid/empty tiles and preserved thermal data. Source processing is not repeated. API/web/identity/science services were not rebuilt. Existing checkpoint helper saved task/session/continuation atomically.

## P5 complete — matched post benchmark

The exact P1 benchmark command was rerun with only `THERMA_GIS_COLD_OUTPUT="$PWD/.artifacts/performance-2026-12-12/after"` and `after.log` substituted; exit 0. `python3 .artifacts/performance-2026-12-12/analyze.py before after`: exit 0. Original API-cold restarts, fresh concurrent sessions, authentication, project/AOI, profile/source-date assertion and full selected-tile map-idle endpoint retained. Browser suites ran sequentially with separate round/output directories; screenshots were captured after the hydration endpoint.

Full hydration median 4869.879 → 4561.143 ms: observed reduction 308.736 ms (6.3397%). Baseline range 3603.776–6099.661 ms; after 4272.466–6465.478 ms. The slowest sample worsened by 5.9973%; target <=3000 ms remains unmet in every sample. Zero API, network, runtime or console errors in both nine-session runs; zero duplicate API requests. This small variable local sample does not establish a reliable causal speedup or a capacity claim. No second optimization iteration. Detailed evidence: `comparison.json`, both `analysis.json`/`waterfalls.html`, original per-round JSON/logs/screenshots/traces.

Final metadata checks: `python3 -O scripts/check_status.py` exit 0 (`state-validation-final.log`); `git diff --check -- services/tile-server/main.py docs/adr/0046-bounded-immutable-cog-range-cache.md docs/validation/TARGETED_PERFORMANCE_2026-12-12.md docs/CONTINUATION.md docs/TASK_STATUS.json SESSION_STATE.md` exit 0 (`diff-check-final.log`). Final status is completed/TARGET_UNMET_TRIAL_REVERTED; no runtime optimization retained.
