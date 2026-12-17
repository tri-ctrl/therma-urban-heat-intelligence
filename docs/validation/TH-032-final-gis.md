# Final Concept B GIS acceptance — 2026-12-11

TH-032 COMPLETED for applicable local research engineering. GIS acceptance,
source package integrity, exclusions, deterministic repeat and installation
verification PASS. Scientific and institutional production acceptance remain unmet. No scientific or institutional production acceptance. ADR0042.

## Reconciliation and retained work

| Checkpoint | Reconciliation |
|---|---|
| M0/M1 | Previously completed; verified and skipped reimplementation. Concept B remains authoritative. |
| M2 | TH030 lazy active panels, snapshot, cancellation, exact-auth deduplication, bounded queue/profile reuse retained; current cold and retry checks pass. |
| M3–M7 | Existing TH031 basemap/layer/identify/context/timeline/comparison/query/dashboard engineering retained; current targeted real-browser/API checks pass. |
| M8 | Existing TH032 immutable proposals/preferences retained; corrected draft retention and drawing during panel collapse. |
| M9 | Existing backend-gated exports retained; corrected geometry metadata and print opening focus. |
| M10 | Final regression, preservation, extracted-source/configuration verification and separate versioned source bundle accepted. |

M2–M9 are requirement reconciliation groupings, not new task IDs or a competing
tracker. The existing task criteria and GIS plan remain authoritative. No new
feature, scientific algorithm, dependency, migration or completed data job.

## Demonstrated defects corrected

1. Unsaved proposal geometry/assumptions were discarded when the inspector unmounted.
   Study-scoped memory now retains exact source/candidate/version input, with explicit
   reopen/start/close reset and unchanged lazy mounting. Dirty drafts cannot export.
2. Inspector collapse stopped active drawing. Only the active drawing editor remains
   mounted behind the hidden panel; full-map three-vertex immutable saves pass.
3. Point hover had no point highlight and mouse leave could retain an outline. Existing
   hover source now covers points, clears on leave/source change and provides concise
   local titles. Hover requests remain zero.
4. NDVI-only display retained the LST Celsius caption. Caption now follows visible
   thermal/optical layers, independent dates, fixed domains and actual analysis support.
5. Geometry download omitted dates/units/legends despite retaining source IDs. It now
   includes verified product provenance, lineage, scientific status and visible legends.
6. Printable view initially scrolled past its heading. Opening focus/scroll now starts
   at the heading; desktop/tablet/mobile captures pass.

Locator, tile-settlement and capture synchronization failures were test corrections,
not additional product defects. Failed/interrupted attempts remain in artifacts.

## Existing 22-scenario acceptance plan

| # | Scenario | Actual evidence |
|---|---|---|
| 1 | Authenticated study · PASS | workspace-final; cold9 sessions |
| 2 | Basemap switching and fallback · PASS | visual-final3widths; API registry checks |
| 3 | Layer visibility · PASS | visual-final; display-retry3widths |
| 4 | Opacity and ordering · PASS | visual-final3widths |
| 5 | Published hotspot selection · PASS | visual-final; workspace-final |
| 6 | Authoritative analytical cell · PASS | visual-final; API exact values/QA/units |
| 7 | Urban object selection · PASS | visual-final; display-retry point facility |
| 8 | Facility filtering · PASS | display-retry actual BUS_STOP point3widths |
| 9 | Requested and clipped context · PASS | visual-final300m; API0/100/300/500m |
| 10 | Linked tables and exact research summaries · PASS | visual-final; common profile API equality |
| 11 | Actual independent observations · PASS | responsive-fixed temporal3PASS |
| 12 | Swipe and synchronized comparison · PASS | responsive-fixed temporal3PASS |
| 13 | Temporary polygon/radius queries · PASS | visual-final3widths; bounded API rejection |
| 14 | Metric line/area and coordinates · PASS | visual-final3widths; coordinate/GeoJSON alternatives |
| 15 | Browse and reopen immutable proposals · PASS | visual-final; export-metadata-final |
| 16 | Edit/save/compare proposal versions · PASS | visual-final; workspace-final; drawing-visual |
| 17 | Preserve map/study/settings · PASS | workspace-final9PASS; visual-final reload |
| 18 | Authorized evidence/geometry/PNG/print · PASS | visual-final; export-metadata-final3PASS |
| 19 | Explicit missing scientific outputs · PASS | visual-final; workspace-final; native-manifest3PASS |
| 20 | Authorization, project/source isolation and release denial · PASS | api-gis8PASS; privacy-manifests3PASS; authenticated browser boundaries |
| 21 | Cold three-session repeated hydration · PASS | cold3rounds x3fresh sessions;0APIerrors |
| 22 | Responsive keyboard/accessibility/overflow · PASS | workspace-final; visual-final axe3widths |

Source: authorized retained Al Reem REAL publications. Browser widths1440/1024/390.
Anonymous/outsider/JWT/redistribution restrictions are tested at the server boundary;
DOM visibility is not treated as authorization evidence. External street/imagery is
not configured: actual local light/dark switching/fallback accepted, licensed-provider
integration remains conditional on real rights/configuration. Original Java44 and
clean V1–V11 installation evidence retained; backend source/schema unchanged.

## Current measurements

Nine fresh sessions over three API restarts, no other test load. Database/tile
caches retained; shared native ARM64 workstation32GiB/10CPU, Docker10CPU/14.79GB.
Same four DB connections and timeouts. Native Chrome and exact locked toolchain.

| Stage | Minimum ms | Maximum ms | Median ms |
|---|---|---|---|
| shellMs | 994.21 | 1487.04 | 1218.94 |
| signInMs | 582.77 | 2256.95 | 1358.80 |
| inventoryMapMs | 839.60 | 1996.40 | 1457.08 |
| authenticatedHydrationMs | 3875.61 | 6153.34 | 5920.49 |
| fullHydrationIncludingTilesMs | 3891.04 | 6266.15 | 5932.12 |

Zero failed API responses; one snapshot and one common analysis per session. No
inactive diagnosis/exposure/impact/report fan-out. First selected-profile hydration
accounts for most cold elapsed time; this measurement does not isolate JVM/database/
browser causes. No evidence justifies increasing pool size or timeouts. Complete
hydration exceeds the original3s target; reliability acceptance does not establish
that latency target or production capacity. No matched-baseline speedup claimed.

One prime and five sequential warm authorized samples per endpoint, all200:

- snapshot: median 57.49 ms; raw samples in warm.json.
- commonProfile: median 59.34 ms; raw samples in warm.json.
- context: median 24.99 ms; raw samples in warm.json.
- cachedRaster: median 64.46 ms; raw samples in warm.json.

## Visual and export evidence

[Actual screenshot index](TH-032-SCREENSHOTS.md):51PNGcaptures including the required
nine states at all three widths. Required matrix reviewed for geographic readability,
clipping, selection, units, dates and missing support. Mobile sheets scroll; paired
unobscured captures retain the same camera/selection. No prototype regeneration.
The blank archived prototype fixture did not prevent actual production acceptance.

Evidence JSON hashes/byte lengths and exact sources pass server/browser checks.
Geometry properties retain authoritative product dates/units/QA/lineage and legends.
Actual attributed PNG and printable views inspected. Research class/review/status and
WorldCover2021 remain explicit; no unavailable scientific result is fabricated.

## Preservation

Protected source/cell/component/object/manifests/approval/migration/configuration/
volume fingerprints exactly equal M1 and this run’s starting snapshot.0activejobs.
All 137 pre-existing proposal versions (including original119) retain exact hashes;
13 additional immutable browser-test versions are distinguished, never replacements.
32 current science/review/approval files and 63 science/review source files against the
protected2.0bundle match. Scientific gates exactly equal: E COMPLETED; S/parent BLOCKED;
V NOT_PERFORMED; comparability DRAFT. No ingestion, processing, credential/config change,
volume deletion, commit or external publication. Original2.0archive SHA256:
`bca183b86c43a97a85cf5a3c89a5f1c609c79fb7a560e9e5f93cf3228c1d50c3`.

## Exact verification commands and artifacts

All commands ran from repository root. Browser prefix was exactly:

```sh
BASE_URL=http://127.0.0.1:3001 THERMA_REAL_GIS_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
```

Each invocation starts `npm --prefix apps/web run test:e2e --`; output directories
below are separate children of `../../.artifacts/TH-032/concept-b-final/`:

| Arguments | Actual result / log |
|---|---|
| `gis-layers.spec.ts gis-intervention.spec.ts --workers=1 --trace=on --output=…/visual-final` |6/6PASS(5.4min), visual-final.log |
| `gis-drawing.spec.ts concept-b-workspace.spec.ts gis-workspace.spec.ts --workers=1 --output=…/workspace-final` |9/9PASS(2.0min), workspace-final.log |
| `gis-export-metadata.spec.ts --workers=1 --output=…/export-metadata-final` |3/3PASS(47.0s), export-metadata-final.log |
| `gis-display-details.spec.ts --workers=1 --output=…/display-retry` |3/3PASS(38.6s), display-retry.log |
| `gis-drawing.spec.ts --workers=1 --output=…/drawing-visual` |3/3PASS(31.0s), drawing-visual.log |
| `gis-drawing.spec.ts --project=desktop --workers=1 --output=…/drawing-desktop-final` |1/1PASS(20.3s); waited for loaded saved geometry before final capture |

The independent temporal tests passed all3widths within responsive-fixed.log; that
run’s single hover timing failure was corrected and fully covered by visual-final.

- `npm --prefix apps/web test -- --maxWorkers=4`:61/61PASS; frontend-freeze.log.
- `THERMA_BUILD_CA_FILE=/etc/ssl/cert.pem docker compose build web`:PASS TypeScript/Vite; web-legends-retry.log. `docker compose up -d --no-deps --wait web`:PASS, web-legends-start.log. The prior temporary CA path was absent; already trusted public system CA used for the build command only, private configuration unchanged.
- `npm --prefix packages/contracts run check`:PASS; contracts.log.
- `python3 -m unittest discover -s tests -v`:19/19PASS; repository.log.
- `python3 -O scripts/check_status.py` and `git diff --check`:PASS at checkpoints.
- `docker compose --profile integration run --rm --no-deps -e THERMA_REAL_GIS=1 -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration -m unittest -v check_gis check_gis_layers check_gis_exports`:8/8PASS(2.039s); api-gis.log.
- `docker compose --profile integration run --rm --no-deps -e THERMA_REAL_VALIDATION=1 -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration -m unittest -v check_tiles.TilePrivacy check_validation`:3/3PASS(1.833s); privacy-manifests.log. No real tile-preparation test/job was run.
- `THERMA_GIS_COLD=1 THERMA_GIS_COLD_OUTPUT="$PWD/.artifacts/TH-032/concept-b-final/cold" PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' python3 scripts/accept_gis_cold.py`:PASS3rounds/9sessions; cold.log, cold/cold-summary.json, cold-statistics.json.
- `docker compose --profile integration run --rm --no-deps -v "$PWD/.artifacts/TH-032/concept-b-final/measure_warm.py:/app/measure_gis_warm.py:ro" -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration measure_gis_warm.py`:all200; warm.log/json.
- `python3 scripts/gis_preservation.py .artifacts/TH-032/concept-b-final/preservation-final.json`:PASS; exact comparison and immutable/science checks in preservation-result.json.
- `python3 scripts/package_research.py --verify .artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz`:PASS411files/original hash.

## Release packaging

Separate versioned3.0source bundle verified, with deterministic full-candidate repeat,
exact extracted hashes, fresh configuration template and extracted current web build.
Unchanged backend/schema clean-install evidence retained. Final metadata snapshot
integrity/repeat and its checksum sidecar are recorded outside packaged source.
Protected2.0archive remains unchanged.

---

## Historical progress and retained failures

The following records predate the final results above.

# Final Concept B GIS acceptance — 2026-12-11

TH032 in_progress. ADR0042 supersedes the prior stop after M1. No new product or
scientific scope. Artifacts: `.artifacts/TH-032/concept-b-final/`.

M0/M1 and TH029–031 accepted evidence retained. Reconciliation grouping M2–M9
covers TH030 loading; TH031 layers, identify/context, temporal comparison, bounded
queries/dashboard; TH032 proposals/preferences/exports. The existing integration
plan does not define separate M2–M9 task records; the original acceptance strings
and 22-scenario GIS plan remain authoritative. No competing tracker is introduced.

## Reconciled work and actual checks

TH030 code and original evidence already implement lazy active panels, one authorized
snapshot/common analysis, exact-auth GET deduplication, per-consumer/underlying abort,
four active reads and bounded queues. Keep pool four and current timeouts. Original
cold measurements are retained, current final cold run remains pending.

Original TH031/TH032 layer/temporal/query/intervention/export implementation reused.
Original browser acceptance21/21 and clean V1–V11 installation evidence retained.
Concept B requires updated panel/source/catalogue helpers, not GIS reimplementation.
Desktop first: layers/temporal2PASS, intervention locator failed after a click outside
the footprint. Corrected to actual map center after collapsing panels. The first
responsive attempt was interrupted at a now-collapsed proposal catalogue; explicitly
reopen catalogue and bound action timeout. Intervention desktop second1PASS (42.1s),
including actual saved version, comparison, evidence/geometry/PNG downloads and print.
Failure/interruption artifacts are retained, not counted as acceptance.

Current actual retained-data API8/8PASS (2.039s), frontend baseline60/60PASS and
build/OpenAPI freshnessPASS. Desktop context/swipe screenshots inspected: geography,
selection, legends, dates and warning labels readable. Full responsive visual checks
remain pending. See api-gis.log, frontend.log, build.log, contracts.log, desktop-first
and intervention-desktop-second logs and associated screenshots/traces/downloads.

## Demonstrated defects and fixes under verification

`draft-regression.log` demonstrates inspector collapse discarded edited saved proposal
geometry. Navigation unmounted the same canvas. Unsaved geometry (including invalid
input), parameters, vertices and dirty state now stay in the mounted authorized study
context in memory, keyed by exact source selection/candidate/version. Fresh candidate
canvases can restore their input on return. Explicit reopen/start/close clears the
draft; member/project/AOI provider boundaries prevent cross-study reuse. Lazy panel
unmount/cancellation remains. Exports reject dirty retained drafts even offstage.
Added actual browser hide/reopen/mode retention assertions and synthetic component
remount/isolation regression; draft-retention-unit.log5/5PASS.

Hover for point facilities had no point highlight, and leaving the canvas could keep
an old outline. Add the existing hover source's point circle, clear on mouseleave/
drawing, and concise native canvas title from local published properties. No hover
API reads or new scientific values. Browser no-request hover regression pending.

A web image build found the previous ephemeral `/tmp/therma-build-ca.pem` absent.
Retry uses the already trusted public `/etc/ssl/cert.pem` only for this build command;
private .env/configuration untouched and TLS verification stays enabled. No new CA,
credential or dependency. Logs draft-web-image.log and system-ca retry retained.

## Preservation

Initial read-only fingerprint exactly equals M1 final. Protected 2.0 archive verifies
411members and original SHA256 bca183b86c43a97a85cf5a3c89a5f1c609c79fb7a560e9e5f93cf3228c1d50c3.
Original119proposal hashes plus current proposal snapshot and science/gate fingerprints
retained for final comparison. No reingestion, processing or scientific promotion.

Remaining: responsive fixed run, visual inspection, cold nine sessions, final
security/export/preservation reconciliation and deterministic versioned3.0bundle.

## Responsive checkpoint

`responsive-fixed.log`:8PASS/1FAIL (desktop hover before resize tile settlement).
`visual-final.log`:6/6PASS, layer and intervention/export flows at all three
widths after two-frame/idle waits; print heading focus/scroll corrected. Actual
`visual-final` default/layer/hotspot/urban/context/unavailable/intervention/print
PNG captures inspected. Paired context-map/intervention-map captures expose the
selected geography beneath mobile sheets. `responsive-fixed` temporal3/3PASS
and swipe/timeline captures retained. No production layout change.

`frontend-fixed.log`:61/61PASS, including remount/isolation draft regression.
`repository.log`:19/19PASS. `privacy-manifests.log`:3/3PASS; private direct tile
access/anonymous API denied; four original native manifest hashes reproduce and
independent reference statistics stay null; scientific release remains409denied.

Remaining map usability check: full three-vertex proposal drawing with the inspector
collapsed (rather than only a single visible-map vertex plus GeoJSON editing).
Reproduce this exact interaction before any additional change. Then final persistent
workspace regression and isolated cold samples; no previous passing GIS work repeated.

## Full drawing, metadata and visible-layer acceptance

`drawing-before.log` reproduced losing active map drawing on inspector collapse.
Only while drawing, the editor now remains mounted behind the hidden panel; its
callbacks remain active on the single map. Other inactive panels still unmount.
`workspace-final.log`:9/9PASS (2.0min), Concept B/responsive navigation+retry/full
three-vertex polygon save at1440/1024/390. No new scientific execution.

Downloaded GeoJSON inspection found source IDs/attribution but no dates, units or
legends. Add the already authorized product provenance/source lineage, scientific
status and visible legends to geometry properties, and legends to evidence display
metadata. `export-metadata-final.log`:3/3PASS (47.0s), actual downloads compared to
hashed server evidence with original2023dates, degree_Celsius and research statuses.

`display-before.log` and ndvi.png reproduced an NDVI-only map wrongly captioned in
Celsius. Caption now follows visible thermal/optical layers and preserves independent
optical date, unitless domain and100m analysis support. Native optical/QA sampling
remains in provenance. First build correctly rejected referring to native sampling
fields absent from the typed snapshot; those references were removed rather than
extending the API. `display-final.log`3locator failures (two shared gis-table classes)
were corrected by selecting the feature table's own summary. `display-retry.log`:
3/3PASS (38.6s), actual NDVI COG, persistence MVT/grey missing, published BUS_STOP
point identify, local no-request hover and pointer-leave cleanup. Captures retained.

Final source builds pass; frontend-final.log61/61PASS. Original API/native/science
evidence retained. Remaining acceptance: isolated final nine cold sessions, warm
samples, final preservation and deterministic source packaging.


## Source release verification

Candidate1 integrity passed507members, but exclusion inspection rejected the archived
prototype smoke-trace ZIP under docs/design. No extraction or publication occurred.
The packager now excludes trace.zip/*-trace.zip names, retaining design PNGs and
explicit synthetic upload ZIP fixtures. package-unit.log4/4PASS and the protected
2.0archive verifier411files/original hashPASS. No existing trace was deleted.

Corrected candidate2:506source members, SHA256
`5826a208eab680a9e4ae6a1b96fc7b01e28e963cc5ce2fe83867324afca5fa4b`.
Full repeat matches exactly. All extracted bytes match the manifest. Private .env,
cert/key material, browser traces, caches, real raster datasets and volumes excluded.
Only3explicit synthetic raster/GPKG/ZIP test fixtures are included. The tracked S3
JSON equals the original public development fixture and Compose development values.

Safely extracted at `/private/tmp/therma-3.0.0-gis-verify-isb0wtgb`. A new private .env
was made from the supplied template only there; existing credentials/configuration
untouched. `docker compose -p therma-gis-package-2ca1fd5a config --quiet`:PASS.
`THERMA_BUILD_CA_FILE=/etc/ssl/cert.pem docker compose -p therma-gis-package-2ca1fd5a build web`
from that extracted directory:PASS current TypeScript/Vite. No containers or volumes
created. Backend/schema clean install evidence retained from therma-it-b4170f2432c8;
unchanged backend/native source verified. This is not a new full-stack install claim.
Logs: package-candidate-2.log, package-candidate-repeat.log, package-exclusions.json,
package-extracted-config.log and package-extracted-web.log.

Final versioned bundle: `.artifacts/release/therma-3.0.0-gis-LOCAL-RESEARCH-ONLY.tar.gz`.
Final SHA256 is in its `.sha256` sidecar and final-package-result.json outside source,
avoiding a self-referential archive hash. Runtime code in the final metadata snapshot
must exactly match the tested candidate2 manifest; final verification/repeat records
that comparison. No institutional production, scientific or operational readiness.

## Completion and limits

The first final-path archive verified506members before status closure; subsequent
metadata-only regeneration records completed task/session/continuation in the bundle.
The final archive must match every tested candidate2 runtime/configuration/script
source hash; final-package-result.json records this and the exact final checksum.
No source edits after final package verification. No eligible pending engineering
task remains. Optional external basemaps need actual licensed approved configuration.
TH012S/parent remain BLOCKED, E COMPLETED, V NOT_PERFORMED, comparability DRAFT.
Complete cold hydration exceeds3s; no production SLA or scientific release claim.

Continuation changed-file inventory: .artifacts/TH-032/concept-b-final/changed-files.json.
Packaging trace exclusion correction is the seventh demonstrated engineering defect;
all corresponding targeted checks pass. All failed attempts remain retained.
