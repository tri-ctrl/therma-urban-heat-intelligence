# TH-011 continuation — optical foundation only

Status: IN_PROGRESS. Do not mark complete: dedicated real land-cover coverage,
production optical jobs/publication, canonical API/client/map integration and their
acceptance are not implemented. No scientific validation or canopy inference.
No human approval blocker is currently identified for the unchanged scope.

## Implemented vertical slice

`packages/science/vegetation.py` implements OPTICAL_NDVI 1.0.0 math and bounded
native-pixel area aggregation to the approved 100 m EPSG:32640 grid. Explicit
per-band scale/offset/nodata, original read masks, SCL QA and water exclusion,
denominator tolerance, negative-index preservation and explicit missing reasons.
Negative reflectance is conservatively excluded with a distinct reason. No silent
clipping or zero-filled missing data. Native 10 m optical and 20 m SCL provenance
remain distinct; categorical QA alignment uses NEAREST only. Native windows
512×512; source AOI envelope <=1 million pixels; target <=2500 cells; GDAL cache
64 MiB, one thread. Unsupported grid/radiometry fails closed. ADR 0013 records the
technical policy and authoritative Copernicus radiometry reference.

The module is NOT enabled in `consumer.py`, Java, public contracts or UI. Existing
INPUT_AUDIT, acquisition, LST and COG paths remain unchanged. Preview artefacts are
local only; no object-store or catalogue registration. SCL is QA, not dedicated
land cover. Canopy fraction is null with a reason.

## Commands and actual results

- `docker compose build science-worker science-worker-test` — final build-3.log,
  42/42 tests passed (3.90 s). Four new scientific format/math regressions cover
  offsets, true zero and negative NDVI, nodata, water/cloud QA, near-zero denominator,
  missing/double radiometry, bounded windows, native masks, exact 100 m weighting,
  20 m QA, all-missing null summaries and absence of canopy/land-cover claims.
  The first build passed 41 tests but emitted an affine multiplication deprecation;
  replaced the per-pixel operation with explicit affine coefficients and retested.
- `docker compose up -d --no-deps --wait science-worker` — healthy. No live approved
  jobs were present; all volumes, configuration and previously published data remain.
- The input snapshot at `.artifacts/TH-011/preview-input.json` contains only exact
  stored Sentinel originals, their checksums/metadata and the unchanged approved
  geometry. It was read via `docker compose exec -T postgres psql -X -U therma_app
  -d therma -tAc` selecting `therma.study_approval` joined to `control.aoi_version`
  for AOI `6862c7ae-8381-586d-9c82-f9b828eeca1c` and the three acquired asset rows
  (nir/red/scl) in the approved project/scene. No schema, data or credential change.
- Exact preview execution:

```sh
docker compose cp scripts/preview_ndvi.py science-worker:/tmp/preview_ndvi.py
docker compose cp .artifacts/TH-011/preview-input.json science-worker:/tmp/ndvi-preview-input.json
docker compose exec -T -e PYTHONPATH=/app science-worker python /tmp/preview_ndvi.py /tmp/ndvi-preview-input.json /tmp/therma-ndvi-preview-v1
docker compose cp science-worker:/tmp/therma-ndvi-preview-v1 .artifacts/TH-011/preview
```

`preview_ndvi.py` independently streams/hashes each private original before
windowed processing; it never downloads from the provider or writes to S3/DB.
Inputs are temporary and removed after use; only local derived preview files remain.

Actual scene S2A_40RBN_20230930_0_L2A, 2023-09-30T07:02:46.869000Z, red/NIR scale
0.0001 and offset -0.1, raw nodata 0. Exact approved 1055 AOI cell IDs, 699 accepted
optical cells, 78.2023704% accepted AOI area. NDVI range -0.0422806293 to 0.621027470.
These are optical QA counts, separate from the unchanged 708 accepted thermal cells.
No cross-sensor association, canopy fraction or cooling result is inferred.

| Preview | Bytes | SHA-256 |
|---|---:|---|
| ndvi.tif | 5651 | 7905444fbcdae32d6b1470466bc6142dbd7ddf4786651f2051be3bbd2429b02f |
| grid-cells.json | 119678 | 8363b6cb82c9ea77535d8f50d171588b6e6f592a7b063dfbccb029922c071acf |

`summary.json` preserves original input hashes, observation date, geometry hash,
radiometry, QA area breakdown and `UNPUBLISHED_TECHNICAL_PREVIEW`; review PENDING,
independent validation NOT_PERFORMED, landCoverStatus NOT_IMPLEMENTED, canopy null.

- Separate native readback (`readback.log`) verified actual raster EPSG/resolution,
  NaN nodata, 699 finite cells, exact JSON null reasons, tags, hashes, min/max and
  exact cell-ID equality with the published thermal grid. Read-only PostGIS query
  confirmed original 708 accepted thermal cells remain. This is technical readback,
  not independent scientific validation.
- `make check` — passed, 8 repository tests; `make smoke` — all dependency readiness,
  native aarch64 and private signed S3 byte checks passed. `git diff --check` and
  status validation passed. All nine runtime services remain healthy.

## Resume work

1. Reconcile this IN_PROGRESS task before TH-012 or TH-013. Keep TH-010 complete;
   do not repeat source ingestion or COG work unnecessarily.
2. Review optical radiometry/negative-reflectance policy and original metadata
   evidence before registering production results; preserve exact approved grid,
   source QA, units, timestamps and lineage. No new approval is needed for unchanged
   geometry/window; stop only for a genuine scientific scope decision.
3. Implement real dedicated land-cover coverage with verified provenance, vintage,
   licence, categorical QA and area fractions. SCL cannot substitute for it. No
   land-cover source has been acquired by this task yet; this is remaining work,
   not a fabricated blocker or completed acceptance.
4. Integrate OPTICAL_NDVI/land cover through durable leased jobs and independent
   byte/result verification, atomic publication, canonical API/client and accessible
   map/evidence. Do not silently enable a prototype runner or reuse synthetic output.
5. Add appropriate coverage/QA/null/lineage/scope integration and browser acceptance,
   run affected builds/tests, then complete only when all TH-011 criteria pass.

Exact approved project/source state and TH-010 test evidence remain in
CONTINUATION.md and validation/TH-010.md. No active approved-project job, commit,
external deployment, credential change, original deletion or volume deletion.
