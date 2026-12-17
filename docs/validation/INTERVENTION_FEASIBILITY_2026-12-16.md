# Intervention feasibility engineering · 2026-12-16

Owner-approved local research extension on the authorized Al Reem study. IF0
recovered the prepared scope and existing acceptance. IF1 extended the proposal
workflow. IF2 introduced spatial screening. IF3 wired descriptive context. IF4
extended Concept B Act. IF5 covered focused checks and local deployment. IF6
records acceptance and continuation. These checkpoints use existing roadmap
references and change no task definitions.

## Implemented behavior and evidence limits

The shared Concept B map, drawing canvas, feature selection, inspector and layer
manager support shade structures, tree planting and cool surfaces. A retained
pedestrian line can seed an editable footprint from a user-entered full width.
Candidates use the existing save, catalogue, reopen and immutable version
workflow. The read-only screening endpoint and version save use one metric
PostGIS calculation. The API clips analytical support to the AOI and refuses
to save outside-AOI footprints. It exposes nearby retained constraints and
intersections with four distinct outcomes. OSM identity and snapshot
2026-12-03T23:00:51Z, manifest hash, supported area and source limitations are
shown as evidence. [API contract](../API_CONTRACT.md#local-intervention-candidate-screening)
and [ADR 0055](../adr/0055-intervention-feasibility-local-research.md).

The retained water selection uses five mapped water/wetland polygons in the
approved catalogue. The evidence supports mapped vegetation-area screening,
with tree and crown inventories unresolved. Earthworks, ownership, rights of
way, clearance, underground utilities, regulatory approval, accessibility and
engineering feasibility remain unknown. Mapped road centre lines and
point infrastructure have no inferred clearance width. Historical WorldCover
2021 class mixtures appear as descriptive coverage. The underlying subcell
locations remain unknown. The inventory remains incomplete.

Planning context shows footprint area, nearby mapped pedestrian lines and
facilities, selected-time partial modelled pedestrian shading, observed LST
and NDVI, mapped/historical vegetation coverage, morphology and WorldPop 2020
estimated residential population. Source dates remain separate. The retained
segment example had a 245 m² initial footprint at 4 m assumed width. The
selected midday baseline showed 0 m modelled shaded within about 63.8 m of
supported pedestrian length. All 63.8 m remained unresolved. The example is a
baseline context result and establishes no confirmed sunlight or intervention
effect.

## Targeted commands and results

Run commands from the repository root. Logs are under
`.artifacts/intervention-feasibility-2026-12-16/`.

```sh
P=.artifacts/intervention-feasibility-2026-12-16
npm --prefix packages/contracts run generate
npm --prefix packages/contracts run check
npm --prefix apps/web exec -- tsc --noEmit -p apps/web/tsconfig.json
npm --prefix apps/web test -- src/ScenarioCanvas.test.tsx src/GisPanels.test.tsx
THERMA_BUILD_CA_FILE=/dev/null docker compose -f compose.yaml -f "$P/targeted.yaml" build api api-test
docker compose up -d --no-deps --no-build --pull never --wait api
THERMA_BUILD_CA_FILE=/dev/null docker compose build web
docker compose up -d --no-deps --no-build --pull never --wait web
docker build --pull=false -f "$P/Dockerfile.science-population" -t therma-science-api:intervention-context .
docker tag therma-science-api:intervention-context therma-science-api:latest
docker compose up -d --no-deps --no-build --pull never --wait science-api
docker compose run --rm --no-deps --entrypoint python -e WORKSPACE_API_URL=http://web/api/v1 \
  -e THERMA_IF_VERSION_EVIDENCE=1 \
  -v "$PWD/tests/integration/check_intervention_feasibility.py:/app/check_intervention_feasibility.py:ro" \
  -v "$PWD/packages/contracts/openapi.json:/app/openapi.json:ro" -v "$PWD/$P:/evidence" \
  integration /app/check_intervention_feasibility.py
BASE_URL=http://127.0.0.1:3001 THERMA_IF_EVIDENCE="$PWD/$P" \
  PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' \
  npm --prefix apps/web run test:e2e -- e2e/intervention-feasibility.spec.ts --project=desktop \
  --workers=1 --trace=on --output="$PWD/$P/browser-attempt-2"
python3 scripts/check_status.py
docker compose config --quiet
git diff --check
```

Java 7/7, React 6/6, OpenAPI contract freshness and TypeScript and web production
build passed. Four production API groups passed. Read-only PostGIS reproduction
matched retained footprint intersection and boundary area. Tests covered
invalid geometry, intervention-specific treatment, insufficient evidence,
anonymous and role restrictions, project/AOI/publication/SYNTHETIC isolation,
immutable predecessor state, candidate export denial, population value export
denial and metadata-only export. The desktop smoke passed with zero application
page errors and zero failed API responses. It created exactly two immutable
versions of one authorized research proposal and verified active map, constraint
layer toggles, context, selection and persistence.

During verification, the first API probe exposed explicit JSON null handling
for a segment-generated footprint and extra nearby geometry columns in the
response. Both were corrected. The first browser attempt caught an inherited
runtime omission. The pedestrian image used `main:app`; the existing private
population route returned 404. The restored image applies the existing
`Dockerfile.population` overlays to the retained pedestrian-ready base and
uses `population_main:app`. It retains the existing shade and population
sources and dependencies. API, web and the affected science API were replaced
locally. No other service was rebuilt or restarted for this extension.

The accepted workflow smoke took 22.6 seconds of test execution. Visual review
found two adjacent constraint labels without sufficient spacing. A web-only
presentation update separated the labels. The same bounded browser case was
run with `THERMA_IF_REUSE_VERSIONS=1` and output `"$PWD/$P/browser-final"` to
verify and capture deployed presentation without adding versions. The final
presentation check passed in 18.9 seconds with zero page or API errors. Seven
actual screenshots were inspected. Each canonical file matches the SHA-256 of
its retained original in `screenshot-index.json`.

| Actual view | Canonical screenshot |
| --- | --- |
| Candidate creation | [01-candidate-creation.png](../../.artifacts/intervention-feasibility-2026-12-16/screenshots/01-candidate-creation.png) |
| Constraint screening and mapped intersection | [02-constraint-screening.png](../../.artifacts/intervention-feasibility-2026-12-16/screenshots/02-constraint-screening.png) |
| Retained pedestrian segment origin | [03-pedestrian-origin.png](../../.artifacts/intervention-feasibility-2026-12-16/screenshots/03-pedestrian-origin.png) |
| Descriptive planning context | [04-planning-context.png](../../.artifacts/intervention-feasibility-2026-12-16/screenshots/04-planning-context.png) |
| Selected-time modelled baseline shade | [05-selected-time-baseline.png](../../.artifacts/intervention-feasibility-2026-12-16/screenshots/05-selected-time-baseline.png) |
| Reopened immutable proposal version | [06-proposal-persistence.png](../../.artifacts/intervention-feasibility-2026-12-16/screenshots/06-proposal-persistence.png) |
| Missing inventory and clipped boundary support | [07-missing-evidence.png](../../.artifacts/intervention-feasibility-2026-12-16/screenshots/07-missing-evidence.png) |

## Deployment and preservation

All nine services are healthy at `http://127.0.0.1:3001` with zero active jobs.
The before/after application table, protected-file and volume fingerprints match
after accounting for the two authorized immutable proposal versions. The audit
convention excludes append-only audit log tables. Both release archives and
all 801 pre-existing volumes are preserved. The numeric origin, applied
migrations, protected configuration and source data remain intact. Exactly
one research proposal was created with versions
`39819b00-6e23-4184-b275-6d22cef89c26` and
`ddedcb1d-c149-4c3c-b1ca-be1838c4f2f0`.

TH-012-E **COMPLETED**, TH-012-S **BLOCKED**, TH-012-V **NOT_PERFORMED** and
comparability **DRAFT**. WorldPop redistribution restrictions remain enforced.
Full regression, benchmarks and raster optimization were outside scope. No
commit or publication. IF0–IF6 are complete. The
[intervention simulation candidate](../product/INTERVENTION_SIMULATION_NEXT_CANDIDATE.md)
records preparation for a future owner request.
