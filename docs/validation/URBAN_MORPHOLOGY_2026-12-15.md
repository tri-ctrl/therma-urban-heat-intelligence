# Urban morphology — local research engineering

Owner authority: URBAN MORPHOLOGY INTELLIGENCE approval, 2026-12-15. UM0–UM7 are
execution checkpoints, not new roadmap task IDs. Engineering only. TH-017 human
exposure and FC0–FC6 remain completed; no completed implementation or comprehensive
acceptance suite was repeated. Concept B and all existing data/security boundaries
remain authoritative. UM0–UM7 are complete; final browser and preservation evidence is recorded below.

The [data completeness report](URBAN_MORPHOLOGY_DATA_COMPLETENESS_2026-12-15.md)
records the actual retained inventory. [ADR0051](../adr/0051-urban-morphology-local-research.md)
defines count, support, union, density, source height and extrusion semantics.
Raw evidence is `.artifacts/urban-morphology-2026-12-15/`.

| Checkpoint | Implemented / verified scope |
| --- | --- |
| UM0 | Recovered prepared scope, current continuation, relevant retained inventory/GIS components and schema 3; no interrupted task or TH-033–046 definitions. Initial working tree preserved; local `.agents` skills absent. |
| UM1 | Read-only geometry/attribute audit: 5,048 urban objects; 193 building-tagged records; 192 valid unique footprint polygons and 1 point excluded from footprint metrics. |
| UM2 | Versioned PostGIS summaries for AOI, polygons and existing object/hotspot contexts, EPSG:6933 areas, unioned coverage, count density, height coverage/distribution and 250 m display bins. |
| UM3 | Reused 78 source-reported OSM heights; 114 unknown. 72 supported extrusions; 6 known tops with missing elevated base. No new dataset, acquisition, inference or terrain asset. |
| UM4 | Concept B Understand morphology mode; existing single map/layers/inspector/shared selection; accessible building browser, hover, 2D/3D controls, pitch/rotation/reset and legends. |
| UM5 | Reused accepted-cell descriptive LST/NDVI statistics for region/footprint union, independent dates/native resolution/QA/support/lineage and optional compatible population context. No causal model. |
| UM6 | Targeted checks; local deployment of API and web only; production browser result recorded below. |
| UM7 | Data/engineering evidence and session/task/continuation checkpoints; vegetation/canopy candidate and shadow prerequisites prepared without implementation. |

Building footprint union is 621,389.80 m² over 8,930,273.93 m² AOI support: 6.95824% mapped
built-up ratio and 21.49990 mapped records/km². Union removes 36,998.53 m² overlapping
area. One crossing footprint is clipped for analysis; original source geometry is
retained for inspection. Count is distinct mapped records with positive intersection,
not verified physical buildings. Overall inventory completeness/total buildings
remain unknown. Zero mapped records never establishes absence.

78 heights are explicit source tags, 8–292 m, with median 96 m and mean 104.48718 m.
Height count coverage is 40.625%; height-supported union covers 39.91214% of footprint
union. 87 records have levels, 14 have levels only. Unit normalization preserves raw
tags; unknown heights remain null with reasons. Source height is relative to local
ground, not a verified measured/geodetic elevation. Rendering bases are explicit
minimum height or the documented local-ground origin; positive minimum levels
without explicit height are not converted. Current 3D is a flat-ground visualization,
not scientific terrain/shadow evidence. Unknown/base-unsupported records stay footprints.

Changed backend components: new `BuildingMorphology` SQL definition and
`BuildingMorphologyController`; extended `GisController` building MVT/features/extent;
reused package-visible `FacilityComparisonController.statistics`. No new microservice,
migration, persistence, worker job, data publication or source-registry entry.
The existing Spring Boot/PostGIS, science services, tile server and SeaweedFS remain.

APIs:

- `POST /api/v1/gis/morphology`: exact study/catalogue plus optional polygon,
  retained object or published hotspot context; shared 0/100/300/500 m buffers; optional
  exact thermal/optical/population publications. Local RESEARCH only.
- Existing `GET /api/v1/gis/features`, `GET /api/v1/gis/extent` and
  `GET /api/v1/gis/tiles/{kind}/{z}/{x}/{y}` accept `kind=building`, using the same
  authorization/publication and MVT paths with stable retained identities.

Changed frontend: new `UrbanMorphology.tsx`; existing `StudyWorkspace`, `GisPanels`,
`useGisMap`, `gis` layer definitions, `ResearchExports` guard text and `study.css`.
Additive OpenAPI DTOs/generated types. Existing WorkspaceLayout, MapToolbar,
WorkspaceMap, StatusNotice, local tokens and authorized in-memory transport reused.
No CesiumJS/Three.js or prototype data. Selected buildings inspect immediately;
geographic summaries and sources remain linked to the same mounted study/map.

Targeted commands/results:

```text
npm --prefix packages/contracts run generate
  PASS: additive building/morphology API definitions and generated types.
npm --prefix apps/web test -- src/UrbanMorphology.test.tsx src/GisPanels.test.tsx
  PASS: 8/8, including unknown/zero/partial support, unsupported or non-building context selection, cancelled
  obsolete responses, source-height/base-only extrusion, camera and building inspector.
npm --prefix apps/web run build
  PASS: TypeScript and Vite; existing bundle-size advisory remains.
docker compose -f compose.yaml -f .artifacts/urban-morphology-2026-12-15/targeted.yaml build api api-test web
  PASS: API/web images; focused Java 9/9 across morphology, geographic validation,
  spatial context, authorization and retained population restrictions.
docker compose up -d --no-deps --wait api web
  PASS: only API/web recreated, zero active jobs before deployment.
docker compose run --rm --no-deps --entrypoint python -e WORKSPACE_API_URL=http://web/api/v1 -v "$PWD/tests/integration/check_urban_morphology.py:/app/check_urban_morphology.py:ro" -v "$PWD/packages/contracts/openapi.json:/app/openapi.json:ro" -v "$PWD/.artifacts/urban-morphology-2026-12-15:/evidence" integration /app/check_urban_morphology.py
  PASS: 7/7 read-only production checks. Independent Shapely EPSG:6933 union/support,
  metric count/density, overlap removal, raw heights/levels/bases, stable UUIDv5,
  actual MVT, AOI/polygon/object/hotspot contexts, differing-source thermal means,
  source dates/hashes, invalid geometry, tenant/synthetic isolation and release 409.
Same integration command, final argument UrbanMorphologyRuntime.test_05_selected_polygon_object_and_hotspot_context_keep_support_explicit
  PASS: 1/1 after empty-footprint reason refinement, including zero mapped support
  with a selected LST source; unavailable footprint statistics remain explicit.
Same integration command, final argument UrbanMorphologyRuntime.test_08_optional_population_adapter_keeps_coverage_and_source_restrictions
  PASS: 1/1 on final API, including exact population source, actual MultiPolygon AOI,
  valid-support versus unknown whole-area total, unauthorized source/research-export
  denial and explicit persistence-population restriction. Together the retained
  core 7 groups and this new group cover 8/8 distinct functional groups; unchanged
  passing checks are reused.
```

Initial TypeScript Readable DTO and test selector option failures are retained in
artifact logs. A new adapter check identified unavailable population context on the
actual MultiPolygon AOI; the adapter now reuses the original population AOI/polygon/
object inputs without modifying population calculations. Its focused check passes.
The initial browser captured all six views before a selector mismatch in the existing
geometry control. A second attempt timed out in Chrome page-fixture setup before
opening the application; the same bounded smoke now applies its timeout at module
level. All initial traces are retained. Corrected build/tests pass. No scientific inputs or tests were
fabricated; frontend fixtures are explicitly SYNTHETIC, production checks use the
retained study and do not generate records. Passing unchanged checks are reused.

No new height source was needed or investigated. Existing OSM attribution/ODbL
obligations remain visible. WorldPop redistribution/export guards remain unchanged;
optional population uses the original local summary service for AOI, user polygons and selected object buffers. Hotspot/persistence
population context remains explicitly restricted. Morphology analysis/download/release purposes fail closed outside RESEARCH.
Generated morphology PNG/print controls are disabled for this local analytical mode;
actual browser screenshots are retained engineering evidence, not product export.

Scientific invariants unchanged: TH-012-E COMPLETED; TH-012-S BLOCKED;
TH-012-V NOT_PERFORMED; comparability DRAFT. 2026 OSM, 2023 LST/NDVI and 2020 population
are independent reference dates. Accepted-cell support is not a subcell QA mask or
street-scale thermal precision. NDVI is not canopy, LST is not air temperature/UTCI,
and spatial co-occurrence is not causation. No floor-area ratio, health-risk,
vulnerability, cooling or shadow prediction. No scientific/external release approval.

Future scope only: [vegetation/canopy candidate](../product/VEGETATION_CANOPY_NEXT_CANDIDATE.md)
and [shadow foundation](../product/URBAN_MORPHOLOGY_SHADOW_FOUNDATION.md). No next
feature implementation, comprehensive acceptance, benchmark or raster optimization.
No commit or publication. Both historical archives, all existing sources/configuration,
credentials, proposals and volumes remain protected.

## Final production browser and screenshots

The single targeted desktop case passed on the final local source: 1/1, test 1.2 min,
total 1.6 min. It verifies the actual authorized study, footprint and height-availability
layers, supported 3D extrusion, unknown footprints, stable map hover/click and linked
inspector, 2D/3D/pitch/rotation/reset, density summary, LST/NDVI context, shared timeline,
optional population coverage, geographic polygon, 300 m building context, generated
export guards, same mounted map and no horizontal overflow. Zero application page
or API HTTP errors. No broad acceptance or performance measurement was run.

Exact command, from `apps/web`:

```sh
BASE_URL=http://127.0.0.1:3001 THERMA_REAL_MORPHOLOGY_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' npm run test:e2e -- e2e/urban-morphology.spec.ts --project=desktop --workers=1 --trace=on --output=../../.artifacts/urban-morphology-2026-12-15/browser-accepted-final
```

Passing output is `browser-accepted-final.log`; complete trace is in the corresponding
unique directory. The earlier selector failure (`browser-production`) and browser
fixture failure (`browser-accepted`) remain separate. No concurrent browser suites
or shared output directory. Finalization reused all passing unchanged builds/tests.

These are actual production screenshots, visually inspected without editing:

| View | Canonical screenshot |
| --- | --- |
| Building footprints | [01-building-footprints.png](../../.artifacts/urban-morphology-2026-12-15/screenshots/01-building-footprints.png) |
| Height availability | [02-building-height-availability.png](../../.artifacts/urban-morphology-2026-12-15/screenshots/02-building-height-availability.png) |
| Supported source-height 3D | [03-supported-3d-buildings.png](../../.artifacts/urban-morphology-2026-12-15/screenshots/03-supported-3d-buildings.png) |
| Building inspector | [04-building-inspector.png](../../.artifacts/urban-morphology-2026-12-15/screenshots/04-building-inspector.png) |
| Geographic summary and density | [05-geographic-morphology-summary.png](../../.artifacts/urban-morphology-2026-12-15/screenshots/05-geographic-morphology-summary.png) |
| Thermal morphology context | [06-thermal-morphology-context.png](../../.artifacts/urban-morphology-2026-12-15/screenshots/06-thermal-morphology-context.png) |

`screenshot-index.json` contains six unique original/canonical paths, byte counts
and SHA256 hashes. Every canonical hash equals its retained original. The current 3D
view uses source-supported heights/bases; grey footprints explicitly retain unknown
height/base support. It is not a validated architectural reconstruction or shadow.

## Final preservation and deployment

`verify_final.py` checks all 13 current runtime source/contract hashes against
`verified-source-hashes.json`, six screenshot copies, 23 protected original file
hashes, both archive hashes and the retained 3.0 checksum file, scientific gates,
all 801 original volumes and 9 healthy services. `final-verification.json` records PASS.
Earlier in this extension, `scripts/gis_preservation.py` captured original database
fingerprints, which equal the retained FC6 baseline (`preservation-result.json`).
Subsequent operations were read-only source/summary checks, source builds and API/web
recreation; no data/approval/proposal/migration mutation or scientific job occurred.
Final active jobs: 0. No archive was generated or overwritten.

Exact preservation/state commands:

```text
python3 scripts/gis_preservation.py .artifacts/urban-morphology-2026-12-15/preservation-after.json
  PASS: database fingerprints/protected files equal retained FC6 baseline; 801 volumes retained.
python3 .artifacts/urban-morphology-2026-12-15/verify_final.py
  PASS: six unique canonical checksums equal originals; 23 protected files, both archives,
  3.0 checksum file, 13 runtime source hashes, scientific gates and 9 healthy services verified.
npm --prefix packages/contracts run check
  PASS: generated contracts current.
python3 scripts/check_status.py
  PASS: schema 3 valid; no interrupted task or new roadmap IDs.
git diff --check
  PASS: no whitespace errors.
```

Both archives preserve their retained hashes:

- THERMA 2.0: `bca183b86c43a97a85cf5a3c89a5f1c609c79fb7a560e9e5f93cf3228c1d50c3`.
- THERMA 3.0: `bc46f04094c6c9427b85d37fe167041daa1123f644ba56e0f4f5b1f0fe6d5b59`.

Only API and web were rebuilt/recreated. All nine services remain healthy and
running at **http://127.0.0.1:3001**. No commit, external deployment or publication.
STOP after UM7. Vegetation/canopy and dynamic shadow remain prepared scopes only;
all scientific/licence restrictions and deferred acceptance/performance work remain.
