# TH-012 — Active A02 checkpoint

Status: IN_PROGRESS, not complete and no approval/credential blocker is asserted.
No A02 production run, database metric, public route, map or published persistence
result is enabled. The 708 accepted original LST cells and completed TH-011 remain.
ADR0015 records the scientific guard and native-provider metadata correction.

## Implemented and tested

`packages/science/hotspots.py` and six explicit SYNTHETIC regression tests:
negative/zero/null observations/anomalies, 30-cell/70% reference guards, exact
grid/hash/area/sensor/season/hour compatibility, unique acquisitions and dates,
timezone-offset deduplication, conflicting-version rejection, clipped AOI area
coverage, per-cell five-observation minimum, eight-neighbour components(minimum3),
and deterministic date-block bootstrap(seed42). Reference alternatives and
scientific approval are separate; no true SUHI inference from an urban median.

`scripts/preview_hotspots.py` reads already published real cells without downloading
or recomputing LST. Exact actual input `.artifacts/TH-012/preflight-input.json`;
output `.artifacts/TH-012/preflight`: one unique September24 observation,1,055 cells,
708 urban-relative reference cells, reference median44.27741813659668°C,
valid projected AOI area0.7920926791133243; zero cells with persistence. This is
UNPUBLISHED_FOUNDATION; matched reference NOT_APPROVED; scientific independent
validation NOT_PERFORMED. Null reason INSUFFICIENT_COMPARABLE_OBSERVATIONS.

## Real source discovery and failed attempts

Existing bounded `acquisition.discover` searched the exact approved AOI and
2023-06-01…2023-09-30 only. Complete page:40 items,26 eligible,8 same Landsat9 /
path160 /row043 candidates. Query/report/STAC metadata retained in
`.artifacts/TH-012/catalogue/catalogue.json`, page SHA-256
`b4616399131398046ea041772b7f97cc88d505321cc1837c215ebef1e3c897b2`.
Additional selected dates June04,June20,August23,September08 each have catalogue
cloud0%; this does not establish native QA, weather matching or usable coverage.

The four idempotent original requests used the unchanged `/ingestion/runs` path,
exact approved project/AOI, LANDSAT, startDate=endDate, maxScenes1,maxPages1,
maxCloudPercent20. `.artifacts/TH-012/acquisition-jobs.json` has exact IDs. All
failed INPUT_INVALID in attempt1, with partial private bytes retained and no asset
catalogue publication. The original September24 scene was not requested again.

A safe diagnostic retry June04 job35b0f4fd-c739-4d95-bb95-94da5a536a25 /
run ae151079-5289-4984-8039-7ad4ffadb8e1 failed attempt1 with the conclusive message
`LANDSAT asset mtl.json: Provider returned unsupported HTTP status404`.
Read-only signing/HEAD diagnostics retained in june04-provider-diagnostic.json
also observed429; native-xml-probe.json verifies same-scene native XML200,22,464 bytes.
No signed URL or credential is written to logs or these retained reports.

## Corrected metadata path and remaining gates

`packages/acquisition/acquisition.py` now reports safe HTTP codes and source names,
rejects unsolicited206, and falls back only from LANDSAT MTL JSON404 to the same
item's advertised native MTL XML. Stores real original XML and explicit fallback
provenance, not a fabricated JSON original. `lst.py`, `lst_job.py` and Java
`IngestionController.java` accept exactly one native JSON/XML metadata original.
Existing JSON behavior, scientific scaling/QA/grid and published assets remain.

Native XML is bounded, rejects DTD/entities, malformed/ambiguous parameters,
incorrect/nonfinite scaling; synthetic regression verifies exact A01 result and
grid-cell JSON equality. Acquisition regression verifies actual native XML bytes,
checksum/format/fallback lineage and no fallback for missing thermal raster.

Commands and results:

- `docker compose build science-worker science-worker-test`:
  build-2.log54 tests(3.31s); build-3.log55(5.00s) after safe partial/status test;
  final build-6.log57(3.77s), including JSON/XML equivalence and native fallback.
- `docker compose build api api-test science-worker science-worker-test`:
  build-4.log passed Java13, worker56 before final fallback test. No migration added.
- Affected starts: `docker compose up -d --no-deps --wait science-worker`, then
  `api science-worker`; start/start-diagnostic/start-xml.log. Verified no live jobs
  before replacing images. Development services healthy; volumes retained.
- Native preflight: copy script/input to worker; `docker compose exec -T
  -e PYTHONPATH=/app science-worker python /tmp/preview_hotspots.py
  /tmp/hotspots-input.json /tmp/therma-hotspots-preflight-v1`; copied outputs back.
  preflight.log reports exact real sufficiency figures above.
- `make check`:8 repository/status/Compose tests pass. `make smoke`:native
  aarch64, private signed storage and dependency readiness pass. `git diff --check`
  and optimized tracker validator pass.

Corrected retries have stable keys ending `-native-xml-v1`; submission response
`.artifacts/TH-012/native-xml-jobs.json`. Poll these durable jobs; never resubmit a
successful original or reset a failed attempt. After actual successful native-QA
publication, submit new LST runs only for these additional scene originals, retain
the original September24 run, check exact grid/timestamps/coverage/comparability,
then finish A02 durable production/API/publication and integration acceptance.

Scientific independent validation remains NOT_PERFORMED. TH-012 cannot be marked
complete based on synthetic fixtures, metadata catalogue hits or one real scene.

## Latest completed real-data milestone

Native XML correction is verified in production. Corrected four acquisitions and
four new LST runs all SUCCEEDED in attempt1. Their exact IDs/stable keys/terminal
manifests are recorded in CONTINUATION.md and
`.artifacts/TH-012/published-additional-observations.json`; submission commands
are retained in this execution's tool record and native-xml-jobs.json /
lst-submissions.jsonl. No active jobs remain; do not repeat these successful jobs.

| Date | Catalogued acquisition bytes (8 assets each) | LST minimum °C | LST maximum °C |
| --- | ---: | ---: | ---: |
| June04 | 104763103 | 38.876060485839844 | 50.74306869506836 |
| June20 | 108266624 | 44.76991653442383 | 59.38714599609375 |
| August23 | 108008400 | 43.17987060546875 | 54.177879333496094 |
| September08 | 88852278 | 39.308414459228516 | 50.500823974609375 |

Catalogued bytes include source metadata; immutable storage deduplicates hashes.
Each new LST run has exactly1,055 approved cell IDs,708 accepted full cells and
79.20926791133243% accepted projected AOI area. Original September24 values/QA and
708 accepted cells remain unchanged. Original bytes, source timestamp, native100m
thermal /30m delivery QA, geometry, format, explicit JSON404 fallback and full
checksums remain in published acquisition/LST manifests. Native pixel-centre QA
valid-land fractions are June04/August23:0.9984882080225761,June20:0.9987905664180609,
September08:0.9986897802862326. These proxy coverage fractions do not assert subpixel
shoreline attribution or independent scientific validation.

Five checksum-verified published cell JSON assets plus original hashes/QA/nulls
and clipped areas were read into multi-scene-input.json. Native LST was not rerun.
`preview_hotspots.py` produced five-scene-preflight:708 cells with five valid dates,
347 null boundary cells;20 cells pass exploratory3K/0.6 persistence,13 belong to3
minimum-size components. This is an unpublished urban-relative alternative, not
matched nonurban SUHI. Weather/elevation/coastal/contemporary-class matching is not
established. The first chronological June04 reference median is46.26479148864746°C;
each scene has its own median against the same708 reference cells.

Re-executed the exact preview from identical stored inputs under a new temporary
output path. `reproducibility.json` verifies byte equality:preflight.json458721 bytes,
SHA2569eb828ed47292f488c0efe16063fa31e9d858831d6302459ebe8776de86ad6f1;
summary.json383 bytes,SHA256adcc9aee5ccfe5863c2ec04a5998c1f3baf4d83e5ce603c104657a18e7a06ff1.
This is technical reproducibility,not independent scientific validation.

Final native build-6.log:57 worker/science tests(3.77s); Java13(build-4.log).
After fix, real completed vegetation2/2(1.080s) and tiles2/2(0.900s) regressions pass.
Final make check8,smoke,contracts,diff/status and all9 service health checks pass.
V7 remains the latest migration. Failed-job history,original data,credentials and
all volumes are preserved. No commit or external deployment occurred. A02 remains unpublished and TH-012
IN_PROGRESS: next implement bounded durable publication,component polygonization,
canonical spatial API and real integration acceptance before completion.

Files changed for TH-012:hotspots.py/test_hotspots.py,preview_hotspots.py,
acquisition.py/test_acquisition.py,lst.py/lst_job.py/test_lst.py,
IngestionController.java,ADR0015,this evidence,CONTINUATION.md,TASK_STATUS.json and
SESSION_STATE.md. Earlier TH-011 file list is in validation/TH-011.md.

## 2026-12-05 — Durable exploratory publication verified

The engineering continuation above is now implemented. See **TH-012.md** and
ADR0016 for complete commands, publication/rollback/retry/API/browser evidence.
Job8ef4ae5d-035d-4ebd-b132-ac1777568657/run25484fa7-e582-47c3-bcff-4f534fb9ff50
succeeded attempt2 after a controlled transient-failure test. V8 adds separate
hotspot tables. Exactly708 cells/five valid dates,347 nulls,three components/13 cells,
79.20926791133243% valid AOI area; numerical result exactly equals the old preview.
Source acquisition/A01/TH-011 was not repeated. All original datasets remain.
Full backend, real-source regressions,24 browser checks and isolated integration
passed. TH-012 is BLOCKED on the unmet scientifically comparable-scene acceptance,
not marked completed. Urban-relative local publication is EXPLORATORY,weather
NOT_ESTABLISHED,matched reference NOT_APPROVED,review PENDING,independent validation
NOT_PERFORMED. TH-013 remains the next independent eligible task.
