> Historical progress record. TH-010 is now COMPLETED; see TH-010.md and the latest TASK_STATUS.json/CONTINUATION.md. The incomplete statements below describe the earlier interrupted state.

# TH-010 continuation — COG foundation only

Status: IN_PROGRESS. Do not mark complete: authenticated raster tiles, MVT,
production COG publication and map integration are not implemented. Tile server
still runs its existing placeholder. No scientific layer-serving claim is made.

Implemented `packages/science/cog.py` COG_PREPARE 1.0.0 using the native GDAL COG
CreateCopy driver. Continuous temperature/fraction overviews use AVERAGE;
categorical QA uses NEAREST. Bound input to one georeferenced band and 250,000
cells, GDAL cache 64 MiB and one thread. Reject source overwrite/existing output,
unknown semantics and noninteger categorical codes. Verify COG layout marker,
overview count, unchanged full-resolution pixels/masks, grid, dtype and all source
tags. These checks are technical; complete standard validation and tile access
acceptance remain pending. Overviews are for display; analysis stays on the
original approved 100 m grid.

Primary reference read before implementation:
https://gdal.org/en/stable/drivers/raster/cog.html . GDAL >=3.6 supports explicit
OVERVIEW_COUNT, including small study rasters that otherwise get no overviews.

Commands/results (logs in `.artifacts/TH-010`):

- `docker compose build science-worker science-worker-test` — 34/34 tests passed
  in 3.11s (`cog-build-1.log`): previous 31 plus three COG pixel/mask/lineage,
  semantic overview and overwrite/unknown-semantics regressions.
- `docker compose up -d --no-deps --wait science-worker` — healthy; existing jobs,
  originals, database configuration and every persistent volume preserved.
- `scripts/preview_lst_cogs.py` reads only original private objects selected from
  the final approved LST run; no catalogue or object-store writes. Exact invocation:

```sh
docker compose exec -T postgres psql -X -U therma_app -d therma -tAc "SELECT json_build_object('projectId','1bdc93b0-c696-5843-8a44-a30d7af9987b','runId','6fadf204-63ad-4a37-bb4b-9b21a1456e8b','assets',json_agg(json_build_object('asset',asset_name,'sha256',sha256,'byteSize',byte_size))) FROM therma.acquired_asset WHERE run_id='6fadf204-63ad-4a37-bb4b-9b21a1456e8b' AND asset_name IN ('surface-temperature-c.tif','valid-land-fraction.tif','missing-reason.tif')" > .artifacts/TH-010/cog-preview-input.json
docker compose cp scripts/preview_lst_cogs.py science-worker:/tmp/preview_lst_cogs.py
docker compose cp .artifacts/TH-010/cog-preview-input.json science-worker:/tmp/cog-preview-input.json
docker compose exec -T -e PYTHONPATH=/app science-worker python /tmp/preview_lst_cogs.py /tmp/cog-preview-input.json /tmp/therma-cog-preview-v1
docker compose cp science-worker:/tmp/therma-cog-preview-v1 .artifacts/TH-010/preview
```

Passed on all three real derived files. Actual overview factors reported by GDAL
are [2,4,9] for these small dimensions; do not invent [2,4,8]. Base pixels and
masks unchanged, 100 m EPSG:32640, original source/AOI/run tags retained.

- Temperature COG: 7,638 bytes, SHA-256
  `758419cf5209e50a386094f9fa2f8b2e1f71ca3f6832e2e59b1084b6e28f6f49`.
- Valid-fraction COG: 3,616 bytes, SHA-256
  `b859ad3d7bfb8dceacf74d5cdab1d4e22f0e7379aa7c24765089c15623c01bdb`.
- Missing-reason COG: 2,739 bytes, SHA-256
  `7474cbc7f1b2f64e97606e7893ea9a7355c05143f211022ddc84a4c6524f5cb7`.

These local previews are UNPUBLISHED, retained under `.artifacts/TH-010/preview`.
They are not registered production assets or externally deployed. Existing TH-009
published outputs and original geometry/data remain unchanged. `make check`,
`make smoke`, contract freshness and `git diff --check` pass.

Resume TH-010 before TH-011/TH-013. Remaining work: standard COG validation and
atomic scoped publication, real raster tile service (Docker contract specifies
TiTiler), MVT, per-project/run authorization, canonical API/client/map integration,
accessible legend/value alternatives, actual tile/isolation/cancellation/integration
and browser acceptance. Build/start all affected services and retain every volume.
No scientific approval is needed again for the exact unchanged approved AOI/window.

## 2026-12-04 implementation recovery (still IN_PROGRESS until final acceptance)

Added COG_PREPARE leased jobs, independent storage/strict rio-cogeo/readback
verification, additive V6 PostGIS tile cells, private TiTiler core 0.24.2 and
PostGIS MVT, Java OIDC/project/run proxy endpoints, canonical contracts/client,
MapLibre raster/QA toggles, fixed 20–65 °C legend, exact paginated cell table and
evidence. ADR 0012 records decisions. No ingestion repeated.

Actual prepared run `9a3eb735-150b-4eeb-b19a-a2949d63266b`, job
`fe8f42ac-ed3b-487f-b42f-af49e90495a4`, source LST run unchanged
`6fadf204-63ad-4a37-bb4b-9b21a1456e8b`. Publication succeeded in attempt 1.
PostGIS contains 1055 cells, exactly 708 accepted. V6 appended; V1–V5 retained.
Source geometry, study, credentials, database, port and every volume preserved.

Commands so far: `docker compose build api api-test science-worker
science-worker-test science-api science-api-test tile-server tile-server-test
web web-test integration` (build-4.log) passed with Java 13 (cached from build-3),
science API 24, worker 36, tiles 7, frontend 21 tests. Build-5 adds independent
changed-cell/pixel and revoked-lease checks: worker 38 passed. Host frontend build
and 21 tests passed. All affected services started with
`docker compose up -d --no-deps --wait api science-api science-worker tile-server web`.
No bootstrap, role reset or volume mutation commands were used.

Real scoped PNG now renders (256×256, 2717 bytes at z14/10668/7041); actual
PostGIS MVT 26313 bytes at the same coordinate. Empty raster/MVT and world tiles
return 200. Initial real suite stopped at a duplicate `Cache-Control: no-store`
header; its correction is building in build-7.log. TiTiler's initial Rasterio
EnvError was corrected by using AWSSession. Build-1 Java ambiguous import fixed;
build-2 cancelled after stalled download; build-3 failed on a truncated public
package-index JSON response; dependency layers were split to reuse the verified
native base. One test invocation selected the older integration image before its
export and failed to find check_tiles.py; retry selected the completed image.
These are retained failed attempts, not task blockers.

Resume final TH-010 acceptance: wait for build-7, start api/tile-server and await
health; rerun real `check_tiles.py` with THERMA_REAL_TILES=1 and same-origin nginx;
run real browser `tiles.spec.ts` with THERMA_REAL_TILES_UI=1 at all viewport sizes;
review screenshots and fix findings; run relevant durable job tests, full isolated
integration, smoke/check/contracts/diff and original AOI/source preservation.
Do not mark completed before passing remaining gates. Current package download
issues are transient and no human approval blocker exists.
