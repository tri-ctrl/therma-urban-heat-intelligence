# Pedestrian shading engineering · 2026-12-16

Owner-approved local research extension. PS0 recovered the prepared scope and
completed shadow evidence. PS1 reconciled retained paths. PS2 implemented the
metric receiver. PS3 integrated the shadow API and facility support. PS4 added
the Concept B view. PS5 covers focused checks and local deployment. PS6 records
evidence, preservation and the next candidate. These checkpoints do not change
roadmap task definitions.

## Retained catalogue inventory

OSM / ODbL snapshot 2026-12-03T23:00:51Z, catalogue
`02a65d64-32ea-4350-bafc-fec62d6e195f`. No additional dataset was acquired.
The 5,048 catalogue records include 1,354 explicit pedestrian-class line
features and three cycleways with `foot=designated`.

| Source classification | Retained line features |
| --- | ---: |
| Crossing footway | 548 |
| Sidewalk footway | 402 |
| Footway without subtype | 377 |
| Steps | 11 |
| Path | 9 |
| Pedestrian street | 5 |
| Foot-designated shared cycleway | 3 |
| Traffic-island footway | 2 |
| Total | 1,357 |

All 1,357 geometries are valid LineStrings with distinct catalogue and OSM
IDs. One is non-simple. Their raw planimetric length is 78,371.72 m before
study clipping. Retained identifiers, version, edit timestamp, geometry type
and validity, source hash and available attributes are recorded in the local
`eligible-source-lines.csv`. Source feature edits span 2017-01-04 through
2026-09-17. Forty-two features have a bridge tag and six have a tunnel tag.
Surface appears on 17, lighting on nine and width on two. Access and wheelchair
tags are absent from eligible lines. Source passability and inventory completeness
remain unknown.

Excluded from line length are 806 crossing nodes, nine footway crossing polygons,
two crossing-tagged construction polygons and 1,526 road-category lines
(including 13 crossing-tagged construction lines). The road-category total is
1,529, of which three are the explicitly foot-designated shared cycleways. Road sidewalk/foot
tags do not identify separately mapped pedestrian geometry. Source count does
not establish pedestrian network connectivity.

## Geographic and time-dependent results

Whole authorized study on 2026-12-16 in Asia/Dubai. The 1,357 mapped segments
contribute 77,169.05 m of deduplicated requested line length. After 48
grade-separated records and occupied footprint portions are excluded from
flat-ground support, 74,142.40 m enter the analysis denominator. The full set
of mapped linework remains visible.

| Selected local time | Modelled shaded length | Share of supported length | Remaining unresolved mapped length |
| --- | ---: | ---: | ---: |
| 09:00 | 7,669.26 m | 10.34% | 69,499.78 m |
| 12:00 | 5,664.70 m | 7.64% | 71,504.35 m |
| 15:00 | 7,787.08 m | 10.50% | 69,381.97 m |

Facility checks reused all three buffer sizes across four types. At midday, the
checked school 300 m buffer had 5,046.15 m of supported line and a valid zero
intersection. The checked hospital 100 m buffer had 198.15 m supported and
2.52 m modelled shaded. The checked park 500 m buffer had 23,015.69 m supported
and 2,583.68 m modelled shaded. The checked transport stop 100 m buffer had
216.30 m supported and a valid zero intersection. These are separate geographic
samples. Overlapping buffers and overlapping source segment metrics must not be
added. Unresolved lengths give no confirmation of sunlit conditions.

## Implementation and controls

- Existing `POST /api/v1/gis/shadows` accepts optional `pedestrianMode` and
  `comparePedestrian`. The existing private `/internal/solar/shadows` executes the
  metric receiver on the authoritative BUILDING_SHADOW 1.0.0 projection before
  its display geometry is serialized. Existing clients retain the shadow
  result shape. OpenAPI and generated frontend types describe the additive
  measurements, line collections and facility metadata.
- Spring authorizes exact project, AOI and catalogue and retrieves retained IDs
  and geometries. Facility context uses the shared facility selection, authorized
  source categories and the existing 100/300/500 m EPSG:32640 buffers. Both
  request and computation bounds remain in force. There is no persistence or
  database migration. [ADR0054](../adr/0054-partial-pedestrian-shading.md)
- Understand → Pedestrian shading reuses the same map, layer manager, inspector,
  linked feature selection and simulation date/time, cancellation and playback.
  It shows mapped, modelled shaded and remaining unresolved lines alongside
  existing building shadows. The same date and receiver can be compared at
  three fixed instants. The feature table and the comparison values are usable
  without interacting with the map.

There are 72 eligible building casters, 114 unknown-height footprints and six
unsupported building bases in the retained shadow model. Terrain, tree shadows,
unrecorded external occluders, grade-separated geometry, accurate heights,
complete shade and verified routes remain outside established support. There is
no temperature, comfort, cooling, personal risk, routing or feasibility model.

## Focused verification and local deployment

Evidence directory `.artifacts/pedestrian-shading-2026-12-16/`. Commands below
are relative to the repository root.

```sh
P=.artifacts/pedestrian-shading-2026-12-16
npm --prefix packages/contracts run generate
npm --prefix packages/contracts run check
npm --prefix apps/web exec -- tsc --noEmit -p apps/web/tsconfig.json
npm --prefix apps/web test -- src/ShadowSimulation.test.tsx
THERMA_BUILD_CA_FILE=/dev/null docker compose build web
THERMA_BUILD_CA_FILE=/dev/null docker compose -f compose.yaml -f "$P/targeted.yaml" build api api-test
docker build --pull=false --target test -f "$P/Dockerfile.science-reuse" -t therma-science-api:pedestrian-focused-test .
docker build --pull=false --target runtime -f "$P/Dockerfile.science-reuse" -t therma-science-api:pedestrian-ready .
docker tag therma-science-api:pedestrian-ready therma-science-api:latest
docker compose up -d --no-deps --no-build --pull never --wait science-api api web
docker compose run --rm --no-deps --entrypoint python -e WORKSPACE_API_URL=http://web/api/v1 \
  -v "$PWD/tests/integration/check_pedestrian_shading.py:/app/check_pedestrian_shading.py:ro" \
  -v "$PWD/packages/contracts/openapi.json:/app/openapi.json:ro" -v "$PWD/$P:/evidence" \
  integration /app/check_pedestrian_shading.py
BASE_URL=http://127.0.0.1:3001 THERMA_REAL_PEDESTRIAN_UI=1 \
  PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' \
  npm --prefix apps/web run test:e2e -- e2e/pedestrian-shading.spec.ts --project=desktop \
  --workers=1 --trace=on --output=../../.artifacts/pedestrian-shading-2026-12-16/browser-final
```

Python 7/7, Java 7/7, frontend 10/10, contract freshness, TypeScript and web build
passed. The four production API groups passed. The metric fixtures cover
overlapping shadow, duplicate and multipart lines, clipping, boundary-only
contacts, grade separation, covered support, and zero versus unsupported.
The production API checks compare geographic metrics with independent PostGIS
calculations. PostGIS brackets shaded length with a 1 mm buffer around the
round-tripped display polygon because coordinate serialization can change the
side of a boundary for coincident lines. The science calculation consumes the
original metric polygon. Time, source lineage, REAL/SYNTHETIC isolation,
authorization and research-only gates were checked.

During verification the independently reproduced length exposed differing
footprint-edge semantics. Footprint interiors and boundaries are now explicitly
excluded. A polygon fixture was moved from a school-buffer centre with no
mapped paths to a retained line. The superseded science build stalled on an
unchanged dependency download. The final local image reused the previously
built pinned dependency layer and reran the focused tests against the final
source. The first browser attempt stopped at a select locator before loading
the feature. The retained trace also shows an unrelated population summary
503. The corrected smoke selects no population source for this pedestrian
check. A second attempt captured the map, segment, summary and time comparison
before waiting on an export control inside a closed disclosure. The final smoke
opens the disclosure before checking the export guard. Full acceptance,
performance and raster work were deferred.


## Browser evidence and final state

The bounded desktop smoke passed in 17.5 seconds of test execution on the
deployed source. It verified both directions of map/table selection, hover, layer
availability, the unchanged observation timeline and mounted map, time comparison,
a 300 m school buffer and disabled map export. The final case recorded zero
application page or API HTTP errors. All six screenshots were inspected visually,
and every canonical SHA-256 matches its retained original in `browser-final`.
The checksum index is recorded in `screenshot-index.json`.

| Actual view | Canonical screenshot |
| --- | --- |
| Pedestrian workspace | [01-pedestrian-workspace.png](../../.artifacts/pedestrian-shading-2026-12-16/screenshots/01-pedestrian-workspace.png) |
| Segment inspection | [02-segment-inspection.png](../../.artifacts/pedestrian-shading-2026-12-16/screenshots/02-segment-inspection.png) |
| Geographic summary | [03-geographic-summary.png](../../.artifacts/pedestrian-shading-2026-12-16/screenshots/03-geographic-summary.png) |
| Time comparison | [04-time-comparison.png](../../.artifacts/pedestrian-shading-2026-12-16/screenshots/04-time-comparison.png) |
| Facility context | [05-facility-context.png](../../.artifacts/pedestrian-shading-2026-12-16/screenshots/05-facility-context.png) |
| Partial support | [06-partial-support.png](../../.artifacts/pedestrian-shading-2026-12-16/screenshots/06-partial-support.png) |

Only API, science API and web were rebuilt and redeployed. All nine services are
healthy at `http://127.0.0.1:3001`, with zero active jobs. The before/after
protected file, database and volume fingerprints match. Both release archives
match their retained checksums and all 801 volumes remain. Existing proposal
versions, source records, migrations, configuration and credentials were
preserved. TH-012-E **COMPLETED**, TH-012-S **BLOCKED**, TH-012-V
**NOT_PERFORMED**, comparability **DRAFT**. WorldPop redistribution and export
restrictions remain in force. No commit or publication.

PS0–PS6 are complete. The [intervention feasibility candidate](../product/INTERVENTION_FEASIBILITY_NEXT_CANDIDATE.md)
is scope only. Stop after pedestrian shading engineering.
