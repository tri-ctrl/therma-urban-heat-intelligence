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

## Object-specific candidate screening (TH-019)

`GET /hotspots/{id}/recommendations` uses the profile selection parameters, with
the component hash in the path. Optional `ruleSetVersion=1.0.0` and comma-separated
`ruleIds` select allowlisted rules; unknown configuration returns400. Bounded object
pages use UUID `cursor` and `limit`1–100(default20). The response preserves full
profile/product evidence, exact rule configuration/hash and individual mapped-object
identity, original WGS84 geometry and clipped metric support. Candidates carry
rationale, required checks, assumptions and explicit null reasons. Unknown height,
canopy, water, maintenance and feasibility cannot become feasibility or cooling
claims. Source completeness remains unknown. Restricted purposes return409;
membership, exact AOI/source algorithms and component checks precede object reads.

## Intervention proposals (TH-020)

`POST /scenarios` creates an immutable proposal version (201), requiring the exact
`selection`, `objectId`, `ruleId`, `ruleSetVersion`, WGS84 `proposalGeometry`, explicit
nullable `parameters` and nullable `predecessorVersionId`. The server verifies one
actual scoped candidate, valid polygon topology, projected area and containment in
the approved AOI. Parameters are assumptions; missing height, crown, transmissivity,
growth, irrigation, cost/date/source and offset-qualified time remain null. Source
evidence, native dates and manifest hashes are retained. Versioning requires the
latest predecessor and same scoped candidate; stale versions return409. Input bounds
and English labels describe software support, never scientific acceptance.

`GET /scenarios/{id}?projectId=&purpose=` reads a specific version. It never replaces
source records. `POST /scenarios/{id}/simulate` is an explicit execution request;
current unavailable inputs return200 with `status=UNAVAILABLE`, machine-readable
missing reasons, `jobId=null` and null shadow/temperature values. It starts no job.
Saving alone does not invoke simulate. All writes require planner/analyst/admin and
project write membership. Read nonmembers receive404; restricted purposes return409.
TH-021 owns shadow implementation; adequate height/DSM/forcing evidence and release
approval remain separate prerequisites. Recommendation query `objectId` now selects
an exact retained object for scenario linkage, under the same scope checks.

TH-021 adds `solarPosition` (MODELLED geometric NREL SPA position or null),
`solarNullReason`, `shadowAlgorithmVersion`, null `shadeHours` with its reason, and
`requiredSources` to explicit simulation availability. Missing time remains null;
when supplied, its actual assumed UTC and the immutable proposal point-on-surface
location are returned with degree units and numerical assumptions. Private science
service calls are authenticated and bounded. Low sun/night are explicit; positions
do not imply irradiance, adequate forcing, actual shade or cooling. Source product,
manifest lineage and restricted release denial are unchanged. See ADR0029.

## Implemented project and AOI contract

TH-027: `POST /reports` accepts exact selection, optional proposal IDs(max10) and
purpose(defaultRESEARCH_EXPORT). Return a REAL/RESEARCH_ONLY envelope with exact
UTF8 contentJson, byte size, SHA256, source product and generated metadata. Content
contains actual profile/diagnosis/exposure, impact/validation availability and optional
proposal/priority evidence. Max5MB; strict scope, audit and restricted release gates.
No synthetic fixtures or approval assertions enter this REAL export. See ADR0035.

TH-025: `POST /validation/status` accepts exact selection and purpose. It reports
actual published-manifest availability, source profile/lineage and separate unmet
scientific gates. It does not execute validation or rerun source processing. Sample
size and reference accuracy statistics remain null, independent validation
NOT_PERFORMED, restricted release false. Client approvals are rejected. The separate
opt-in `check_validation.py` verifies local native manifest bytes/repeated outputs;
technical test success never changes review status. See ADR0033.

TH-024: `POST /impact/evaluate` accepts exact ScenarioSelection, nullable beforeRunId,
afterRunId and controlComponentId, plus purpose. Supplied observations must be
published for the same project/AOI with increasing native timestamps; a mapped
control must differ from target and belong to the same source run. Control geometry,
QA summaries, dates and hashes propagate. Current actual results are NOT_EVALUATED
with null impact/uncertainty, machine-readable gaps and required sources; no job.
Client approvals/observations are rejected; release is gated. See ADR0032.

TH-023: `POST /priorities/evaluate` accepts projectId,1–20 distinct scenarioVersionIds,
three explicit weights and purpose. Fixed dimensionless bounds0–1, all-mandatory
missing policy, stable UUID tie break and sensitivity alternatives are returned with
full source comparisons. Client metrics are rejected. Current exposure/feasibility
are null and actual proposals are unranked. No ROI or personal-risk inference.
Project/AOI/source scope and release policy are enforced; see ADR0031.

TH-022: `GET /scenarios/{id}/comparison?projectId=&purpose=` returns the immutable
source scenario, product/lineage, EPSG32640 baseline/proposal footprint areas,
intersection/union/difference and nullable assumed cost. Optional saved parameters
`costQuantity`, `unitCostAed`, `costUnit`(m2/m/item) supplement `costDate`/`costSource`.
Only the complete quantity-times-price expression yields a USER_ASSUMED AED cost;
missing inputs have explicit reasons. Earlier definitions without new fields remain
readable. Areas do not indicate shade/benefit; actual shade and temperature changes
remain null. Membership/release checks run before geometry calculation. See ADR0030.

`packages/contracts/openapi.json` is the schema source for the implemented project
list/create/read, scoped membership assignment and AOI list/read/version/archive
routes. Scientific response shapes remain preparatory. Run `npm ci` and
`npm run generate` or `npm run check` in `packages/contracts`. Generated declarations
live in `apps/web/src/api/generated.d.ts`. Running API integration tests validate
responses against this schema, including RFC 9457 errors.

All domain endpoints require an OIDC bearer token for `therma-api`, verified by
the Java resource server. Nonmembers receive 404; read-only memberships receive
403 for writes. POST `/projects/{projectId}/aois` creates a new AOI, or a new
immutable version when `predecessorVersionId` is supplied. Stale versions return
409. DELETE archives while preserving versions. Lists use UUID `cursor` and
`limit` (1–100). Project admins can PUT `/projects/{projectId}/members/{memberSubject}`
with `role` (admin/planner/analyst/reviewer); self-role changes are rejected.

See ADR 0006 for exact geometry limits, role policy and local identity behavior.
No geometry response claims a measured thermal observation or scientific validation.

## Custom uploads and catalogue

POST `/datasets/upload` requires projectId, a plain supported filename, byteSize,
SHA-256 and the explicit UploadProfile. PUT `/datasets/{id}/content` sends immutable
original bytes as application/octet-stream with the same project-authorized bearer
token. No storage URL is exposed. POST `/datasets/{id}/finalize` performs structural
inspection; GET `/datasets?projectId=...` and GET `/datasets/{id}` return catalogue
metadata. UUID cursor pagination remains bounded to 100. See canonical OpenAPI
and ADR 0007 for fields, limits and retry semantics. READY is structural only;
scientific review remains PENDING. REJECTED originals remain private and retained.

## Durable jobs and provenance (TH-008)

POST `/analysis/runs` returns 202 with a Job (`jobId` equals resource `id`, plus
`runId`). Supply projectId, immutable aoiVersionId, algorithmId, algorithmVersion,
datasetIds, config and an `Idempotency-Key` header. Only `INPUT_AUDIT 1.0.0` with
an empty config is currently enabled, for SYNTHETIC projects only. It verifies
READY input bytes and preserves metadata; it performs no scientific calculation.
Identical project/key/request reuse returns the existing job; changed reuse is 409.
See ADR 0008 for quotas, leases, retry rules, cancellation and publication fencing.

GET `/jobs?projectId=...` uses UUID pagination; GET `/jobs/{id}` returns state,
progress, attempt and sanitized failure code. POST `/jobs/{id}/cancel` revokes an
active attempt and is idempotent for terminal jobs. GET `/jobs/{id}/events` replays
up to 100 durable SSE records, then closes; use Last-Event-ID to resume, or poll
GET job. GET `/runs/{id}/manifest` returns 409 until verified atomic publication,
and returns 404 to a nonmember. Manifest output contains lineage and scientific
review status PENDING, with no storage keys or signed URLs. Internal worker routes
are deliberately excluded from the public OpenAPI surface and require service
identity before database access. Private staging prefixes derive from project,
run and opaque attempt identifiers; clients cannot supply arbitrary paths.

## Approved REAL acquisition

`POST /api/v1/ingestion/runs` accepts `projectId`, `aoiVersionId`, `provider`
(`LANDSAT`, `SENTINEL2`, `OSM`) and `config`, with project-scoped `Idempotency-Key`.
It creates an `ACQUIRE` 1.0.0 run in the existing durable job protocol. Only an
active REAL AOI version with an exact proposal/geometry/source approval match
can run. Config dates must stay within the approved study; summer filtering is
always June–September. Cloud, scene/page limits, minimum valid coverage, ST
uncertainty and cloud distance are configurable. OSM dates do not select a
historical map: its current base timestamp and unknown historical alignment are
recorded explicitly. No arbitrary source URLs or storage keys are accepted.

Existing `/jobs`, cancellation, event replay and `/runs/{id}/manifest` routes
apply. The manifest is a discriminated SYNTHETIC audit or REAL acquisition union.
REAL evidence links approval ID, exact AOI hash, study, full source provenance,
unsigned STAC snapshots, collection licensing, acquisition config, native QA
coverage and checksummed originals. `NO_VALID_OBSERVATIONS` is an explicit
acquisition outcome, not zero temperature or a validated result. Scientific
review remains PENDING even when technical publication succeeds.

`GET /api/v1/ingestion/assets?projectId=...` lists the project-scoped acquired
catalogue with cursor pagination. SHA-256 object addressing deduplicates bytes;
source identity plus checksum preserves revised upstream products. Staging
results and publishing require a live internal lease; the verifier independently
reads and hashes each original before catalogue/manifests commit together.

Sentinel acquisition can request `referenceDatetime` (explicit offset or UTC) and
`sentinelMatchDays` (default 15). Eligibility is recorded separately from paired
scientific inference, which stays disabled. Raw STAC licence fields are retained
alongside authoritative provider use terms. OSM can fall back to the permitted
Geofabrik regional original with verified MD5, native bounded extraction and
explicitly derived context/lineage. Regional source and complete ways can extend
outside the approved AOI; historical alignment and completeness remain unknown.

## Observed Landsat surface-temperature processing

`POST /api/v1/analysis/lst/runs` accepts projectId, approved aoiVersionId,
provider `LANDSAT_LST`, thermalAssetId and config with an Idempotency-Key. Select
an acquired ST_B10 asset in that project; require its one exact original QA/MTL set.
The same durable job and manifest routes apply. Config supports minValidFraction,
maxStUncertaintyK, minCloudDistanceKm and excludeBoundaryCells. Approved 100 m grid
and EPSG:32640 cannot be silently changed. The default excludes mixed AOI boundary
cells. Outputs have distinct temperature/fraction/class units and explicit missing
reasons. Evidence and result review remain OBSERVED and PENDING respectively.

## Published COG and vector tiles

POST `/analysis/tiles/runs` takes projectId/sourceRunId and Idempotency-Key and
returns a cancellable COG_PREPARE job. The source must be a published LST run in
that project. It reuses source bytes and does not recompute LST or repeat ingestion.
GET `/tiles/layers?projectId=...&aoiVersionId=...` lists successful immutable display
runs. GET `/tiles/cells?projectId=...&runId=...&cursor=0&limit=50` returns original
100 m values and explicit missing reasons; limit is 1–100. Both raster and vector
tile routes require projectId/runId and verified bearer membership, with bounded
Web Mercator coordinates (z 0–18). Invalid coordinates return 400, nonmembers or
unpublished/wrong-project runs 404, upstream failure 503. All responses use no-store.

Raster tiles are 256 px PNG with a fixed 20–65 °C scale and transparent nodata.
MVT layer `lst_cells` has stable numeric feature IDs plus cell_id, original
surface_temperature_c (omitted if missing), null_reason and valid_fraction. Display
clipping/simplification never changes stored scientific values or the 100 m grid.
COG publication includes strict structural and independent source-readback checks;
scientific review remains PENDING and independent validation NOT_PERFORMED.

## Vegetation and historical land-cover context

POST `/analysis/vegetation/runs` accepts projectId, approved aoiVersionId and an
acquired Sentinel red opticalAssetId, with Idempotency-Key. Unknown fields fail
closed. The one matching red/NIR/SCL product must have an observation time in the
approved summer study. Grid, CRS and radiometry follow versioned A03 policies.
The durable job reuses originals and registers NDVI, strict COG, exact cells and
ESA WorldCover 2021 context only after separate technical reproduction.

GET `/vegetation/layers` requires projectId/aoiVersionId; GET `/vegetation/cells`
requires projectId/runId and supports ordinal cursor plus limit 1–100. Cells
contain unitless NDVI, optical valid fraction and null reason, plus independent
land-cover valid fraction, class fractions and land-cover null reason. Fraction
denominators include missing area. An unavailable classification is null with
its reason. The manifest preserves original source hashes, dates, licence,
class codes, source vintage and explicit temporal mismatch.

Existing scoped tile routes accept successful VEGETATION runs. NDVI PNGs use the
fixed −1…+1 palette; MVT `vegetation_cells` exposes `ndvi`, stable cell_id,
null_reason and optical valid_fraction. Existing LST runs retain their original
palette and layer names. Membership, no-store and bounded request policies apply.
WorldCover is MODELLED 2021 historical context; NDVI is OBSERVED. Canopy fraction
remains null, historicalAlignment false, studyPeriodInferenceEnabled false,
review PENDING and independent validation NOT_PERFORMED.

## Exploratory persistence (A02)

`POST /api/v1/analysis/hotspots/runs` accepts projectId, aoiVersionId, 1–20 distinct
published sourceRunIds and explicit referenceKind `URBAN_RELATIVE`, with the usual
Idempotency-Key. Exact active REAL approval and project scope are required. Source
ordering does not change request identity. Matched-reference requests fail closed.
No source acquisition or LST recomputation occurs.

`GET /api/v1/hotspots/layers?projectId=&aoiVersionId=` lists successful exploratory
runs. `/hotspots/cells?projectId=&runId=&cursor=0&limit=50` exposes counts, median
anomaly/IQR in K, persistence, interval, clipped cell area and missing reasons.
`/hotspots?projectId=&runId=&cursor=&limit=50` returns stable components, member IDs,
metric area and WGS84 MultiPolygon geometry. All are scoped and no-store; previews
and failed/unfinished runs are unavailable. Maximum page size is 100.

The summary retains original source runs, per-scene reference/coverage, config,
PARTIAL comparability, weather NOT_ESTABLISHED, matched reference NOT_APPROVED,
review PENDING, independent validation NOT_PERFORMED and operationalUse false.
See ADR 0016 and the canonical OpenAPI types. This is sampled urban-relative LST
persistence, not approved matched SUHI or long-term climatological evidence.

## Urban object catalogue (TH-013)

`POST /analysis/urban-objects/runs` accepts `projectId`, `aoiVersionId` and
`contextAssetId`, plus `Idempotency-Key`. The source must be a retained successful
OSM `context.geojson` asset for the exact approved REAL project/AOI. No download,
buffer, population or thermal association is performed. `URBAN_OBJECTS` 1.0.0
uses existing durable jobs and independently reproduced atomic publication.

`GET /urban-objects/catalogues?projectId=&aoiVersionId=` lists successful catalogues.
`GET /urban-objects?projectId=&runId=&cursor=&limit=&category=` returns a stable UUID
page, at most 100 objects. Optional categories: BUILDING, SCHOOL, HOSPITAL,
BUS_STOP, PARK, PEDESTRIAN_PATH, ROAD, OTHER. Objects can have multiple categories.
Each includes source ID/version/update time, explicit timestamp null reason,
original selected geometry/tags and source asset/run/checksum. The existing run
manifest includes acquisition manifest hash, source/PBF hashes, ODbL attribution,
snapshot time, duplicate/exclusion counts and method limitations. Same-tag closed
way line/area pairs collapse only when line equals area boundary; original area
geometry is retained. Stable IDs remain independent of export order and run.

These are current mapped objects with unknown completeness and historical alignment
false. Missing records never establish absence. Review remains PENDING and
independent validation NOT_PERFORMED. Context buffers and heat profiles remain
behind TH-014/TH-015 dependencies, including unresolved TH-012 comparability.

## Research spatial context (TH-014)

`GET /spatial-context` requires projectId,aoiVersionId,hotspotRunId,catalogueRunId,
componentId; optional bufferMeters(0/100/300/500),cursor,limit(1–100),purpose.
Sources must be published for the exact REAL project/AOI with expected algorithms.
Metric clipping and category unions preserve source objects and report unknown
completeness separately from AOI support. Product metadata retains full original
summaries, source run/manifest hashes and limitations. Current maturity EXPLORATORY;
review PENDING, independent validation NOT_PERFORMED, operationalUse false.
RESEARCH and labelled RESEARCH_EXPORT are allowed. SCIENTIFIC_RELEASE and
OPERATIONAL_RELEASE return409 at the backend. Client labels cannot promote status.
See ADR0019/0020 and the canonical OpenAPI schemas.

## Descriptive hotspot profiles (TH-015)

`GET /heat-profiles` adds lstRunId and vegetationRunId to the context selection
parameters (no object pagination). Compatible published100m metric grids are required.
Returned component means/ranges retain accepted counts, QA reasons, support and each
source's native recorded acquisition timestamp. Historical2021 class areas are
separate; canopy null with reason; pairedInferenceEnabled false. Source hashes,
review/validation limitations and backend release restrictions are inherited.

## Research heat diagnosis (TH-016)

`GET /heat-diagnoses` uses the exact profile selection parameters and delegates
project/AOI/source/component/purpose authorization to the existing profile boundary.
HEAT_DIAGNOSIS1.0.0 returns separately dated OBSERVED descriptive findings and
ASSOCIATED mapped spatial co-occurrence, complete source profile/manifest lineage,
QA/support and limitations. Co-occurrence is not quantified thermal attribution.
Vegetation/heat coefficient and predictive evaluation metrics remain null with
explicit missing-input reasons. Paired inference remains disabled and forged query
labels cannot enable it or promote maturity. Restricted release returns409.

## Facility and population-proxy indicators (TH-017)

`GET /exposure-summaries` uses profile selection parameters and the same scoped
source/purpose checks. EXPOSURE_SUMMARY1.0.0 reports distinct mapped schools,
hospitals, bus stops and pedestrian paths, including clipped union path length.
Categories are separate indicators and cannot be added as people. Missing real
licensed population-count inputs yield null residential proxy; occupancy and
person-hours have separate null reasons. Original profile/context/provenance and
unknown source completeness are preserved. Client population values are ignored;
scientific/operational release remains denied.
# GIS research views (TH-031)

The canonical OpenAPI/generated client includes `/gis/basemaps`, administrator-only
`PUT /gis/basemaps/{id}`, `/gis/tiles/{kind}/{z}/{x}/{y}`, `/gis/features`, `/gis/extent`,
`/gis/statistics`, `/gis/context-geometry` and `POST /gis/query`. Every data route
requires exact authorized project/AOI/publication identity. Feature pages return
authoritative database values/QA/geometry/source hashes; raster colours are never
sampled. MVT limits2MiB/2,000features and urban zoom13+ preserve bounded rendering.
Temporary geometries are never saved as AOIs. See ADR0039 for bounds and URL policy.

`GET /scenarios` adds a bounded exact-study catalogue of immutable user proposal
versions and geometry, separate from scientific observations. Existing version read,
save, comparison, input checks and backend release policy remain authoritative.

Local basemap backgrounds require no external network. Configured HTTPS tile hosts
must also satisfy the independent hosting CSP; the retained default is same-origin.
No credentials or signed URLs are accepted. WMS/WMTS are compatible XYZ display
templates, never numerical data or unrestricted backend URL proxies.

## Shared intervention and research exports (TH-032)

`GET /scenarios` returns bounded latest immutable versions for the exact active AOI.
An explicit version read includes latestVersion so an older definition is reopened
read-only. `GET /scenarios/{id}/versions/{version}/comparison` requires the same
authorized scenario and returns both source definitions, footprint/overlap/added/
removed geometry areas and changed assumptions. Shadow/cooling remain null.

`POST /gis/exports` validates project membership, active AOI, exact successful REAL
publications and selected feature/component/proposal scope. `purpose` is checked by
the existing server research-product policy: SCIENTIFIC_RELEASE and
OPERATIONAL_RELEASE return409; unknown promotion fields return400. Selected-feature
identity must belong to the selected publication; it cannot export a different run.
The response retains the existing UTF8 contentJson/contentBytes/contentSha256
research-only envelope, actual dates/units/native support/QA/lineage, attribution
and missing-input limitations. Original imagery/whole catalogues are not exported.
Pixel snapshots of configured basemaps additionally require exportAllowed rights;
local light/dark background snapshots work without external sources. Display
preferences or client labels never authorize data access or restricted release.

## Local vegetation intelligence extension — 2026-12-16

`POST /api/v1/gis/vegetation` accepts exact project/AOI/catalogue and optional
selected LST/NDVI/population publications, one optional polygon/object/hotspot
support, existing0/100/300/500m buffers and local `RESEARCH` purpose only.
VEGETATION_PROFILE1.0.0 reuses published data; it submits no job or source request.
Project membership, REAL isolation and exact successful-publication checks precede
analysis. Restricted export/release purposes fail409. No new export route exists.

Response: unioned explicit vegetation-tagged polygon area/ratio and separate
park/garden context, requested/AOI support, geographic observed LST/NDVI summaries,
joint accepted-cell support, optional existing population context, historical2021
cell-mixture class estimates, bounded map feature collections, hashes, dates,
licences, limitations and explicit unsupported/null indicators. Mapped zero is
valid inventory data, never proof of absence. Outside support is null. Actual
vegetation total, canopy extent/fraction, tree count and vegetation height remain
unsupported. The compact population response omits its per-cell distribution;
source restrictions and scientific gates remain unchanged.

Optional `screening` has nullable `maximumMappedRatio`, `maximumNdvi`,
`minimumLstC`, `minimumPopulation`. At least one threshold is required when enabled;
AND logic excludes any cell lacking a requested indicator. Population uses original
native-footprint allocations on valid support within selected thermal cells.
Candidate counts are descriptive; no score, suitability or risk classification.
Feature collections are capped at2500grid cells /2000inventory objects; overflow
fails rather than silently truncating. Temporary geometry is bounded to25km² and
within5km of the study, without editing its AOI.

`POST /api/v1/facilities/comparisons` adds `vegetation` and `historicalLandCover`
per facility, using these same definitions and100/300/500m clipped supports.
Overlapping population buffers remain non-additive. See ADR0052 and the vegetation
validation/data reports. No scientific, shadow, cooling or external release approval.

## Partial geometric shadow simulation — local research

`POST /api/v1/gis/shadows` accepts exact `projectId`, `aoiVersionId`,
`catalogueRunId`, optional temporary polygon or retained `objectId`,
`bufferMeters` (0/100/300/500), `date`, `localTime` (15-minute step), explicit IANA
`timezone` and `purpose: RESEARCH`. Study AOI is the default receiver; object
buffers reuse existing facility-context semantics. Asia/Dubai is the UI default.
It accepts no caster heights, geometry inventories, validation or release attestations.

The service authorizes the active study and successful REAL URBAN_OBJECTS publication,
then calls the existing private science API `/internal/solar/shadows`. That one
versioned path returns partial supported-building ground-shadow union, clipped
intersection, requested/supported areas, modelled fraction, footprint area,
eligible/excluded/unknown counts, explicit civil/UTC time, solar methodology,
source evidence, geometry layers and limitations. `modelledUnionedShadowAreaM2`
uses authorized study AOI; `modelledShadowIntersectionAreaM2` uses the requested
AOI-supported receiver. Fraction denominator is `supportedAreaM2`, including
mapped footprints. All mapped polygon footprints are excluded from ground shadows.

`status: PARTIAL` is a successfully calculated incomplete model, including valid
zero intersection. `UNSUPPORTED` carries a reason and no shadow geometry/metrics
when computation, night/low-sun, eligibility or geographic support prevents a
result. Some preflight input/size limits return422with an explicit message instead.
Never interpret unmodelled space as confirmed sunlight. No complete observed
shade, shade duration, temperature, comfort, health or intervention result exists.

Bounded capacity returns429; unavailable dependencies return503. Project/source
isolation returns404; authentication401; restricted release/export409. Original
population/scientific/export guards are unchanged. No persistent results or source
mutation. See ADR0053 and `SHADOW_SIMULATION_2026-12-16.md` for bounds and evidence.

## Local intervention candidate screening

`POST /scenarios/screening` accepts exact `projectId`, `aoiVersionId` and optional
`catalogueRunId`, one of `SHADE_STRUCTURE`, `TREE_PLANTING` and `COOL_SURFACE`,
and `purpose: RESEARCH`. Supply a single closed WGS84 polygon with at most 256
positions, or an `origin` with a retained pedestrian `segmentId` and assumed
full `widthMeters` (1–30). A supplied polygon takes precedence after editing;
the origin remains provenance. The response returns the candidate area,
AOI-clipped support, per-constraint status, metric overlaps, bounded overlays,
and 100 m mapped pedestrian and facility context. Missing data returns null
with a reason. The OSM snapshot and manifest accompany mapped results.

`POST /scenarios` also accepts the intervention draft variant with the exact
geographic selection, intervention type, optional origin, a polygon,
explicitly nullable parameters and `predecessorVersionId`. Persistence uses the
same immutable store and the same screening calculation. Saving requires the
whole polygon to be within the AOI. Versions retain the original selection,
intervention type and origin. The existing list, get and footprint version
comparison routes work for both variants. Candidate versions are local
research only. Legacy baseline-cost comparison, scenario execution and
research-export routes do not execute, compare or export intervention candidate
results. The standalone context endpoints and WorldPop licence guards remain
authoritative. See [ADR 0055](adr/0055-intervention-feasibility-local-research.md).

## Local research intervention simulation

`POST /api/v1/scenarios/intervention-preview` takes the exact project, study
and retained urban catalogue IDs, `purpose: RESEARCH`, a simulation context
and one proposal. The context includes date, quarter-hour local time and
timezone, plus the AOI default, a bounded polygon or a retained facility ID
and a 100, 300 or 500 m buffer. A proposal contains its type, editable
WGS84 polygon and applicable assumptions.

The response includes the matched partial building shadow union, intervention
and combined shadow unions, additional modelled shadow and corresponding
supported pedestrian metrics. An unavailable value is null with a reason.
Cool surface proposals have footprint and material context only. The result
carries review PENDING, independent validation NOT_PERFORMED, comparability
DRAFT and `exportAllowed: false`.

`POST /api/v1/scenarios` optionally stores the intervention simulation
definition and server-derived evidence in the immutable proposal version.
`POST /api/v1/scenarios/{id}/simulate` replays a configured version against
its pinned catalogue manifest and returns the version ID. Both calls retain
the existing project authorization and research-only release constraints.
