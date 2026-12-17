# TH-017 owner-approved population engineering continuation

2026-12-12 implementation; finalized 2026-12-15. **Eligible engineering complete.** The owner explicitly approved the prepared
TH-017 engineering extension and existing F0–F7 checkpoints for local research.
This supersedes the historical tracking blocker recorded below. Original TH-017
acceptance/history and TH-029–032 completion remain intact; no new task IDs or typed
edges were invented. Engineering approval is not scientific approval, independent
validation or external release permission. [ADR0049](../adr/0049-human-exposure-local-research-extension.md)
records the decision and source restrictions. F0 was recovered without repetition;
the existing raster was reused, with no repeated provider download or discovery.

## Exact WorldPop source and rights

The product is [catalogue6514](https://hub.worldpop.org/geodata/summary?id=6514),
*The spatial distribution of population in2020, United Arab Emirates*,
`Global_2000_2020/2020/ARE/are_ppp_2020.tif`, unadjusted to UN totals, production
2018-11-01, DOI10.5258/SOTON/WP00645. No separate semantic version is published;
the catalogue, production date, exact URL and retained SHA256 identify the version.
The [linked product model metadata](https://hub.worldpop.org/tabs/gdata/html/6514/report_prj_2020_ARE.html)
describes Random Forest-based dasymetric disaggregation of administrative counts,
using an Oman-based model and remotely sensed/ancillary covariates including OSM
roads/waterways. Its diagnostics do not independently validate UAE population.
Units are estimated persons per native cell, not density or actual occupancy.

The exact product page states [CC BY4.0](https://creativecommons.org/licenses/by/4.0/legalcode.en)
and an OSM-derived [ODbL exception](https://opendatacommons.org/licenses/odbl/1-0/).
Both listed licences permit local use, processing and derivatives. Public sharing
under CC BY requires attribution, licence/source links and modification notices;
ODbL public derivative use/conveyance additionally has attribution, share-alike and
access conditions. The applicability of the exception to this final modelled product
remains unresolved. Local research processing/visualization proceeds within the
rights common to both; no CC BY-only external redistribution claim is made.
Official legal pages are retained in the extension evidence directory.

The source metadata retains the official full recommended citation, WorldPop/CIESIN
2018 credit, Global High Resolution Population Denominators Project, funder
OPP1134076, DOI/source/licence links and OSM covariate attribution. THERMA cropping,
COG conversion, equal-area density and aggregation are explicitly identified as
derivatives. Population assets/derived-value downloads and exports are denied.
Affected map PNG/print controls are disabled and their execution paths reject them;
backend GIS exports disable snapshots when population is selected. Metadata-only
research envelopes exclude population values and raster assets. Runtime artifacts
are outside source packaging and known restricted population raster filenames are
excluded explicitly. No release archive was built or external publication made.

## Source integrity, population conservation and coverage

The unchanged original is44,823,410bytes, SHA256
`1f4a1881efed08bdbcc836fa6fed614e2699b12e072367641be82b1b3ebbbfa1`.
Its native grid is WGS84/EPSG4326,6324×4298, float32,3arc seconds, NoData−99999.
The provider-published digest remains unavailable; local checksum, original HTTPS
receipt and independent stored-byte verification are distinguished from a provider
checksum. The new adapter scans the national raster blockwise for finite,
nonnegative valid counts and checks integrity, georeferencing, exact grid/support,
AOI intersection, checksum and lineage. Original bytes are never rewritten.

Final immutable local population run:
`8b831675-c538-4243-b846-70c45c151681`, POPULATION1.1.0, SUCCEEDED on attempt1.
The existing worker lease, heartbeat/cancellation/fence, checksum-addressed storage,
science-API independent reproduction and atomic publication are reused. No service
or migration was added. Original applied migrations, sources and scientific
algorithms remain untouched.

Count and density COGs preserve the native grid. Display cells wholly outside the
approved AOI are masked; full boundary-cell values/footprints remain intact so
partial selection counts are allocated from the complete native cell. Nearest
COG overviews and nearest rendering are display only, never interpolated analysis.
Population allocation/density/support areas use EPSG6933 equal-area geometry.
Existing100/300/500m buffers and the5km authorization vicinity use EPSG32640 metre
geometry. Geographic clipping and population area denominators use equal-area
support; no degree-based area is treated as square metres.

The original `allocate_counts`1.0.0 and its tests remain byte-identical. Additive1.1.0
reuses native-source lineage/count/grid validation through actual UTM
transformation, validates analytical targets/overlap directly in their EPSG6933
analysis CRS, then computes population weights on equal-area footprints. Valid
clipped slivers remain intact; a regression covers a real selected thermal cell
whose sliver degenerates if reprojected solely for validation. The assumption is uniform density within each native source cell;
shared-corner projected edges are straight chords. Maximum2500source/target cells,
25km² queries and bounded output sizes fail explicitly rather than truncate.

Final REAL conservation on equivalent native-window support:

| Check | Actual result |
| --- | --- |
| Native source-window count sum |8265.038092136383estimated persons |
| Full native-support allocated sum |8265.038092136383estimated persons |
| Full support conservation error |0.0persons |
| AOI known contribution |5685.890964005543estimated persons on valid support |
| Adjacent equal-area AOI partition error |−1.8189894035458565×10⁻¹²persons |
| AOI valid source coverage |92.0679037336%; remainder7.9320962664%unknown |
| Whole-AOI total / whole-AOI density |null, missing-source reason; no extrapolation |
| Authorized COG readback AOI aggregation |Matches original native-source AOI contribution within1e−8persons |

These are bounded native-window/AOI numerical checks, not national population
validation or independent population accuracy evidence. Statistical uncertainty is
unknown. Valid zero remains0; NoData, outside authorized support, invalid/unsupported
geometry and missing inputs have separate unavailable reasons. Full/partial cells,
adjacent polygons, boundaries, NoData/zero, outside coverage, invalid geometry and
CRS transformation are tested with explicitly SYNTHETIC fixtures and the retained
REAL source where applicable. Synthetic fixtures never enter REAL publications.

Earlier UTM population run`069dd590-833d-4588-a467-9070d5e3ea81` is retained as
superseded engineering evidence and excluded from current query/tile/inventory
eligibility. Its numerical results are superseded by equal-area1.1.0. The first
failed staging job remains in history; missing SHA256 object metadata was corrected
without changing original bytes. No completed LST/NDVI/hotspot job was recreated.

## Functional slice and API

Authorized local summaries support the study AOI, temporary polygon/radius query
geometry, selected published thermal cells and retained mapped facility geometries
with direct/100/300/500m context as applicable. All support is clipped to the approved
AOI. Facility points/lines require a positive buffer to define population area.
The existing inventory supplies SCHOOL, HOSPITAL, PARK, BUS_STOP and PEDESTRIAN_PATH
categories plus the other retained mapped records; no duplicate facility dataset or
fabricated category/attribute/occupancy was introduced. Results retain exact tags,
source identities, snapshots/checksums, missing timestamp reasons and catalogue
lineage. LST context and facility-selected NDVI context retain independent observation
dates and coverage. AOI-only population summaries do not request unused whole-AOI
NDVI statistics; they return an explicit facility-context reason while preserving
any supplied optical source identity. Occupancy and medical vulnerability remain unknown.

One selected published LST acquisition supplies accepted100m cell footprints for
population-weighted observed surface temperature, per-cell descriptive distribution
and joint valid analytical support. Original within-cell QA fractions remain in
thermal source evidence; no subcell QA position is inferred.2020 population,
2023 LST and2026 mapped facilities are explicitly different vintages. This is
residential spatial overlap, not real-time monitoring, people at overpass, personal
exposure, air-temperature exposure, UTCI, medical vulnerability or validated health
risk. No arbitrary risk score or persistence-based population-at-risk claim is
available; the DRAFT comparability policy remains authoritative.

| Endpoint | Implemented capability |
| --- | --- |
|`POST /api/v1/ingestion/runs`|Fixed `POPULATION` provider, exact approved REAL project/AOI, empty config and idempotency key; retained-source job only |
|`GET /api/v1/population/datasets`|Published eligible source metadata, year, native/analysis resolution, coverage, attribution and restrictions |
|`GET /api/v1/population/tiles/{count\|density}/{z}/{x}/{y}`|Authorized local native raster display; project/AOI/run and REAL isolation |
|`POST /api/v1/population/summaries`|AOI/polygon/thermal-cell/facility support, equal-area counts/density, selected-date LST overlap and independent optical context |
|`GET /api/v1/population/exports/metadata`|Hashed metadata-only research envelope; optional selected LST date/provenance, no population values/assets |
|`POST /api/v1/population/exports`|Explicit409redistribution denial |
|`POST /api/v1/gis/exports`|Additive population metadata identity and backend snapshot denial |

Existing Spring membership/publication policies and internal service authentication
are reused. No arbitrary source URL, user-supplied count, review attestation or
maturity override is accepted. Anonymous requests are401; unauthorized/cross-project/
wrong-AOI/run/SYNTHETIC substitution is denied. Scientific/operational release and
population distribution requests fail closed. DATA-POPULATION availability is a
local published-data fact only; it does not approve scientific use or release.

## Concept B workspace and exports

`PopulationContext.tsx` supplies the scoped inventory, `PopulationPanel` and
`usePopulationMap` in the existing `StudyWorkspace`. `gis.ts` adds distribution,
density and descriptive overlap to the existing layer manager with toggles,
opacity, source identity and meaningful units/legends. Count display is0–10estimated
persons per native cell; density display is0–1500estimated persons/km²; higher values
saturate and NoData is transparent. These scales cover the candidate's observed
AOI-window count range2.3665–5.8662; they are display scales, not risk thresholds.
LST overlap retains the existing20–65°C scale and includes population weights only
on valid joint analytical support.

The existing map, toolbar, feature inspector/table, temporary drawing/query tools,
timeline, AppHeader, WorkspaceLayout, local tokens, statuses and dialogs remain.
Understand shows coverage, separate known/whole-area values, reference year,
native/analysis resolution, actual LST date, temporal mismatch, unknown uncertainty,
allocation/source evidence and licence restrictions. Timeline/source changes clear
obsolete overlap geometry and abort obsolete summaries. Missing data is displayed
as unavailable; source-less and failed states have explicit messages/retry. Login
and project management were not redesigned. Synthetic demo storage remains isolated.

`ResearchExports` blocks affected PNG/print exports. A dedicated metadata-only
population download verifies the existing hashed envelope before saving source,
date, resolution, coverage, method, attribution and restrictions. It contains no
population raster or derived population values. Unresolved rights are enforced,
not inferred away from generic WorldPop terms.

## Verification and deployment checkpoint

Final API/browser/preservation results and canonical screenshot index are recorded
in the finalization addendum below. Passing unchanged checks are reused. Relevant
commands and logs are in `.artifacts/human-exposure-2026-12-12/extension/`.
Comprehensive feature acceptance, mobile/tablet/accessibility expansion, full
TH-032 acceptance, performance benchmarks and raster optimization are deferred.
The original<=3000ms hydration target remains unmet; no benchmark was repeated.

All104protected original hashes are preserved, including both release archives,
credentials/configuration, applied migrations, original Python service source/
Dockerfiles, scientific algorithms/tests, local tokens/fonts and identity. The
extension uses additive Python entrypoints/Dockerfiles and a Compose overlay for
the same existing services. Original database fingerprints are compared excluding
only the two explicitly identified new population publications. No source dataset,
proposal version, migration or volume is removed/overwritten. No commit or external
publication. Scientific E COMPLETED, S BLOCKED, V NOT_PERFORMED and policy DRAFT remain.

## F7 finalization — 2026-12-15

Recovered the retained F6 completion and finished F7. F0, source acquisition,
completed discovery, successful functional tests and the passing production browser
smoke were reused. No production source changed during this finalization, so no
rebuild, container replacement or repeated browser suite was required. The current
owner continuation reaffirms engineering-only authorization. Original TH-017
acceptance, history and typed dependencies are preserved; the separate
`engineering_extension` and `human_exposure_phase` now record completion. The
tracker still contains exactly TH-001–TH-032. DATA-POPULATION is AVAILABLE only for
the actual authorized local publication; all scientific/release gates are unchanged.

| Checkpoint | Final disposition |
| --- | --- |
| F0 | Completed recovery reused |
| F1 | Exact product/source rights checked; local research permitted; redistribution applicability unresolved and affected exports disabled |
| F2 | Retained original verified and local POPULATION 1.1.0 publication reproduced independently |
| F3 | Equal-area allocation, native-support conservation and descriptive single-date LST overlap completed |
| F4 | Retained facility context and 100/300/500 m buffers completed for available categories |
| F5 | Authorized APIs and existing Concept B GIS integration completed |
| F6 | Metadata-only research export and affected export restrictions completed |
| F7 | Targeted evidence, production screenshots, preservation, health and repository checks completed |

Passing implementation evidence retained without rerunning unchanged software:

| Check | Result and retained evidence |
| --- | --- |
| Population correctness, including retained REAL conservation and selected-cell sliver | 6/6 PASS; `extension/population-final-tests.log`, `real-conservation-final.json` |
| Java/API policy tests | 46/46 PASS; `extension/api-final-build-tests.log` |
| Web component suite | 68/68 PASS; `extension/web-final-equal-area-tests.log` |
| Latest targeted population/component/tile authorization subset | 7/7 PASS; `extension/web-targeted-final-tests.log`; this subset overlaps earlier tests |
| Private population routes | 3/3 PASS; `extension/private-route-tests.log` |
| Packaging restrictions | 5/5 PASS; `extension/package-final-tests.log`; restricted assets tested with fixtures, no real release archive created |
| Production API functional groups | Groups 02–05 PASS in `extension/api-accepted-functional.log`; corrected AOI group 01 PASS separately in `extension/api-final-aoi-functional.log` |
| Bounded production desktop browser | 1/1 PASS; `extension/browser-final-verified.log`, actual login, exact REAL study, distribution/density tiles, toggles/opacity, AOI/overlap/polygon/facility context and metadata download |

The retained API run initially failed group 01 with a storage-unavailable response;
the corrected AOI-only rerun passed. This is consolidated group evidence, not a
claim that the earlier five-group invocation passed as a whole. Earlier failed and
interrupted API/browser attempts remain retained. Browser acceptance reports zero
application page exceptions, zero API HTTP errors and no document horizontal
overflow. The selected LST acquisition in its downloaded metadata is
2023-06-20T06:45:53.828981Z, explicitly separate from WorldPop 2020.

Fresh finalization checks: state tests 6/6, typed dependency tests 7/7, repository
validator and `git diff --check` PASS. All nine existing services are healthy and
the numeric production origin returns HTTP 200. No active jobs. Rechecked all
104 protected hashes against the retained pre-extension/R6 originals, ten original
database fingerprints, 150 retained proposal-version hashes and all 801 original
Docker volumes. All are preserved. Database comparisons exclude only the two
explicitly identified additive population runs, preserving the superseded run.
The original raster receipt and all six production screenshots were checked again;
canonical copies match their retained originals individually. The metadata-only
download's byte length and SHA256 envelope also match.

Both protected archives remain unchanged:

- `.artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz`: SHA256 `bca183b86c43a97a85cf5a3c89a5f1c609c79fb7a560e9e5f93cf3228c1d50c3`.
- `.artifacts/release/therma-3.0.0-gis-LOCAL-RESEARCH-ONLY.tar.gz`: SHA256 `bc46f04094c6c9427b85d37fe167041daa1123f644ba56e0f4f5b1f0fe6d5b59`.

Canonical production screenshots, with original paths and individual checksums in
[the verified index](../../.artifacts/human-exposure-2026-12-12/extension/screenshot-index.json):

- [Population distribution](../../.artifacts/human-exposure-2026-12-12/extension/screenshots/01-population-count-map.png).
- [Population density](../../.artifacts/human-exposure-2026-12-12/extension/screenshots/02-population-density-map.png).
- [AOI population summary](../../.artifacts/human-exposure-2026-12-12/extension/screenshots/03-population-aoi-summary.png).
- [Single-date descriptive overlap](../../.artifacts/human-exposure-2026-12-12/extension/screenshots/04-single-date-population-overlap.png).
- [Geographic polygon](../../.artifacts/human-exposure-2026-12-12/extension/screenshots/05-geographic-population-polygon.png).
- [School context, 300 m](../../.artifacts/human-exposure-2026-12-12/extension/screenshots/06-school-context-300m.png).

Exact finalization/check commands, run from the repository root:

```sh
python3 scripts/gis_preservation.py .artifacts/human-exposure-2026-12-12/extension/f7-recovery-2026-12-15/preservation.json --exclude-run 069dd590-833d-4588-a467-9070d5e3ea81 --exclude-run 8b831675-c538-4243-b846-70c45c151681
python3 .artifacts/human-exposure-2026-12-12/extension/f7-recovery-2026-12-15/verify_recovery.py
python3 -m unittest discover -s tests -p test_state.py -v
python3 -m unittest discover -s tests -p test_dependencies.py -v
python3 .artifacts/human-exposure-2026-12-12/extension/finalize_extension.py
python3 scripts/check_status.py
git diff --check
docker compose ps --format '{{.Service}} {{.State}} {{.Health}}'
curl --fail --silent --show-error --max-time 10 -I http://127.0.0.1:3001/
```

All listed commands passed. An initial ad hoc hash check encountered the host's
older Python without `hashlib.file_digest`; the local evidence helper was corrected
to use bounded streaming SHA256 and the complete check passed. This did not change
production code or source bytes. Current evidence is in
[finalization.json](../../.artifacts/human-exposure-2026-12-12/extension/finalization.json),
[preservation-check.json](../../.artifacts/human-exposure-2026-12-12/extension/f7-recovery-2026-12-15/preservation-check.json)
and [the hashed reused-test index](../../.artifacts/human-exposure-2026-12-12/extension/f7-recovery-2026-12-15/reused-evidence.json).

No eligible engineering checkpoint remains blocked. External population
redistribution remains disabled pending product-specific CC BY/ODbL resolution;
provider-published checksum and local statistical population uncertainty remain
unavailable. TH-012-E COMPLETED, TH-012-S BLOCKED, TH-012-V NOT_PERFORMED and
comparability DRAFT remain unchanged. Persistence-based exposure, scientific and
operational release remain restricted. Comprehensive acceptance, expanded
mobile/tablet/accessibility checks, full TH-032 acceptance, performance benchmarks
and raster optimization are deferred. The historical <=3000 ms hydration target
remains unmet; no benchmark was repeated.

Application left running at http://127.0.0.1:3001. No commit or external publication.
Stop here. Recommended next feature, requiring a new owner request: compare several
existing facilities using the same selected-date descriptive population/LST context,
explicit valid coverage and source vintages, without risk rankings or new models.

---

# Historical F0/F1 evidence retained unchanged

# Human exposure — F0 recovery and F1 candidate evidence

2026-12-12. F0 recovered; F1 acquisition/structural assessment performed, source
selection provisional. Production F2–F7 are blocked on missing authoritative
roadmap definitions or owner tracking choice. No new population feature is
deployed. [ADR0048](../adr/0048-human-exposure-roadmap-reconciliation.md) and
[the concrete slice](../product/HUMAN_EXPOSURE_ENGINEERING_SCOPE.md) record the
decision. [Follow-on inventory](../product/HUMAN_EXPOSURE_FOLLOW_ON_BACKLOG.md)
is documentation only.

## Roadmap and scientific state

Read relevant AGENTS/README/continuation/session/task, roadmap/dependency,
requirements/design/Docker references, ADR0019/0025, draft comparability protocol,
unsigned review checklist and population/exposure/GIS/job/export implementation.
Local `.agents/skills` is absent in the repository and checked ancestors. No
subagents. Existing staged/unstaged/untracked changes preserved.

`python3 scripts/check_status.py`: 32 tasks, 31 completed, TH-012 blocked, zero
pending/in_progress, Ready none. No interrupted task. TH-029–032 stay completed.
Search finds no TH-033–046 definitions; TH-033 appears only in previous STOP text.
`tests/test_state.py` explicitly expects TH-001–032. No task IDs/edges invented.

| Requested task/gate | Actual recovered state and dependency consequence |
| --- | --- |
| TH-033 | Absent; cannot determine acceptance/prerequisites or complete unspecified requirements. Existing qualified-review package and unsigned template retained. |
| TH-034 / TH-035 | Both absent; dependencies and acceptance unknown. |
| TH-036 | Absent; no IMPLEMENTATION/SCIENTIFIC_EXECUTION edges to evaluate. Cannot assert this specific task is eligible. |
| TH-017 | Completed research engineering; TH-014/015 and RESEARCH-A02 implementation prerequisites satisfied. DATA-POPULATION UNAVAILABLE at SCIENTIFIC_EXECUTION. |
| TH-012-E / S / V | COMPLETED / BLOCKED / NOT_PERFORMED, unchanged. Policy 1.0.0 DRAFT, review PENDING_REVIEW, release approval BLOCKED. |

This missing-definition blocker does not mean pending comparability blocks all
independent population engineering. ADR0019 permits existing TH-017 engineering.
Owner clarification requested: supply TH-033–046 or choose a TH-017 research
extension through the existing GIS integration. F2 waits for that resolution;
original completed tasks are not silently reopened.

Existing scientific prerequisites include the draft policy, native-QA/sensitivity
assessments, acquisition/weather/reference evidence and qualified-review package
with unsigned authenticated-review template. Remaining S gaps include justified
weather/solar/antecedent criteria, station adequacy, reference stability and
qualifying scene coverage. No independent reviewer decision can be fabricated.
Source acquisition neither resolves S nor validates LST or exposure.

## Existing capability and gaps

| Area | Existing reusable implementation | Missing |
| --- | --- | --- |
| Population | Custom `population_count` inspection; bounded `allocate_counts` 1.0.0, synthetic conservation/missing tests | Scoped REAL source registration, adapter/job/snapshot/reproduction/atomic publication and real conservation evidence |
| Exposure | `/api/v1/exposure-summaries`, `ExposureSummary`, shared `/study/analysis`; separate null population/occupancy/person-hours | AOI/polygon/buffer profiles, single-date population/LST joint support, reference year/resolution and descriptive distributions |
| Urban objects | Stable retained OSM tags/geometry/provenance; SCHOOL/HOSPITAL/BUS_STOP/PARK/PEDESTRIAN_PATH plus buildings/roads/other; direct/100/300/500 m clipped context | Facility-selected population and observed thermal/vegetation profiles; no fabricated categories/attributes/occupancy |
| GIS | Concept B shared shell/map, `gis.ts`, FeatureInspector/FeatureTable, timeline, bounded temporary polygons | Additive population layers/contracts and Understand/inspector/query integration |
| Exports | Hashed authorized research envelopes, source/geometry/snapshot/print restrictions | Population source/year/method/joint support and facility lineage; redistribution applicability |

## F1 source assessment

Provisional single source: archived WorldPop UAE 2020, catalogue 6514,
`are_ppp_2020.tif` without `_UNadj`. A fixed national count raster fits the first
bounded adapter. No population grid is registered/published in THERMA.

Official references verified 2026-12-12: [WorldPop dataset](https://hub.worldpop.org/geodata/summary?id=6514),
[model/covariate metadata](https://hub.worldpop.org/tabs/gdata/html/6514/report_prj_2020_ARE.html),
[selection guidance](https://www.worldpop.org/choosing-the-right-worldpop-population-data-for-you/).
Alternatives evaluated at catalogue level: [GHS-POP R2023A](https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php)
and [official wizard](https://human-settlement.emergency.copernicus.eu/downloadWizard.php)
offer residential grids including 2020 and 100 m/3 arc seconds; no GHSL download
or integration performed. [Official UAE aggregate statistics](https://fcsc.gov.ae/wp-content/uploads/2025/04/UAE-Numbers-50-Years-English.pdf)
do not supply a verified licensed compatible AOI grid in this assessment. Newer
WorldPop R2025A is labelled alpha by its listing; it was not substituted.

| Verified item | Evidence |
| --- | --- |
| Availability/size | Official HTTPS 200, no credentials/payment; 44,823,410 bytes agrees with Content-Length, about 42.75 MiB |
| Local SHA256 receipt | `1f4a1881efed08bdbcc836fa6fed614e2699b12e072367641be82b1b3ebbbfa1`; no provider digest obtained, so independent provider-checksum verification NOT performed |
| Semantics/year | Modelled persons per cell, reference 2020, production 2018; projected historical residential proxy, not observed occupancy or a contemporaneous AOI census |
| Native grid | 6324 × 4298, single float32, EPSG:4326, affine transform, 3 arc seconds; about 100 m at equator, not constant 100 m metric support |
| Coverage envelope | Bounds 51.112083144,22.497083445,56.382083123,26.078750097 contain approved Al Reem AOI |
| NoData/storage | -99999, striped TIFF, no overviews; not an existing COG. Preserve missing mask separately from zero |
| AOI support | EPSG:32640 geometric check: 8,938,347.9821 m² AOI, 8,229,352.0543 m² valid (92.0679%), 708,995.9278 m² NoData (7.9321%). Source coverage only; no population aggregation or thermal joint-coverage result |
| Bounding window | 51 × 44 cells, 1538 valid/706 missing, no valid zero; finite nonnegative values. These window counts are not AOI population totals |
| Licence/attribution | Provider states CC BY 4.0, credits WorldPop/CIESIN, DOI 10.5258/SOTON/WP00645; also states ODbL for OSM-derived datasets. This product's covariates include OSM roads, so dataset-specific exception applicability remains unresolved. No unrestricted raster redistribution assumed |

Source bytes, metadata and HTTPS headers are retained locally. Preserve attribution,
source DOI and licence links. No raster export permission inferred. Local model
uncertainty is unknown; provider Oman-based model diagnostics are not independent
UAE validation. Missing-mask/coastline cause is unresolved, not zero population.
Keep 2020 population versus 2023 thermal and 2026 facilities explicit. No paid
source, fabricated occupancy, second provider integration or gate promotion.

## Checks and commands

All 104 protected hashes initially equal retained R6 originals. Candidate raster
structural/coverage script PASS. Existing population tests 3/3 PASS (0.004 s),
explicit SYNTHETIC fixtures only: full/partial conservation, NoData/zero/outside,
density rejection, overlap, invalid counts and missing lineage. No REAL aggregation
or conservation test performed for the unimplemented feature.

Initial isolated checks failed to start with exit 125 because the running worker's
old image digest is absent from the local store. Retained logs; reran using the
already available `therma-science-worker` tag without pull/build/container changes.
Both checks passed in network-off/read-only-root/512 MiB isolated containers.
Exact argv/results: `.artifacts/human-exposure-2026-12-12/{source-inspection,population-core-tests}-command.json`.

Executed from repository root; download headers/results retained:

```sh
python3 scripts/check_status.py
rg -n --glob '!package-lock.json' --glob '!generated.d.ts' 'TH-0(3[3-9]|4[0-6])' docs SESSION_STATE.md AGENTS.md .github scripts tests
curl --fail --silent --show-error --max-time 30 --dump-header .artifacts/human-exposure-2026-12-12/source/metadata.headers 'https://hub.worldpop.org/tabs/gdata/html/6514/report_prj_2020_ARE.html' -o .artifacts/human-exposure-2026-12-12/source/metadata.html
curl --fail --silent --show-error --max-time 30 'https://hub.worldpop.org/geodata/summary?id=6514' -o .artifacts/human-exposure-2026-12-12/source/source-page.html
curl --fail --silent --show-error --max-time 120 --max-filesize 60000000 --dump-header .artifacts/human-exposure-2026-12-12/source/download.headers 'https://data.worldpop.org/GIS/Population/Global_2000_2020/2020/ARE/are_ppp_2020.tif' -o .artifacts/human-exposure-2026-12-12/source/are_ppp_2020.tif
node .artifacts/human-exposure-2026-12-12/browser/smoke.cjs
node .artifacts/human-exposure-2026-12-12/browser-smoke-final/smoke.cjs
```

Production smoke PASS at 1440 × 1000: actual local Keycloak authentication,
project library, existing authorized REAL Al Reem AOI, loaded geographic map,
Understand/Who is affected profile, current population-null reason and pending
scientific labels. The same canvas remains mounted; zero page exceptions and
HTTP errors. The first attempt failed only because the script opened Why is it
hot rather than Who is affected before looking for population text; that failed
attempt is retained. The corrected independent final path passed. No production
source correction was needed. Final screenshots capture login, project library,
map and the exposure workspace; the profile's population text is asserted in the
DOM and is below the inspector's initial scroll position in the full-page capture.

Five unique canonical screenshots match all five retained original checksums in
`.artifacts/human-exposure-2026-12-12/screenshot-index.json`. Login, project library
and workspace captures were visually inspected. Canonical paths:

- `.artifacts/human-exposure-2026-12-12/screenshots/01-sign-in.png`
- `.artifacts/human-exposure-2026-12-12/screenshots/02-keycloak-login.png`
- `.artifacts/human-exposure-2026-12-12/screenshots/03-project-workspace.png`
- `.artifacts/human-exposure-2026-12-12/screenshots/04-real-study-map.png`
- `.artifacts/human-exposure-2026-12-12/screenshots/05-existing-exposure-null.png`

Repository state 6/6 and typed dependency 7/7 tests PASS; validator and
`git diff --check` PASS. All nine existing services healthy. No service source
changed, so no build/recreation/deployment was needed. Application remains at
http://127.0.0.1:3001/ and project library at
http://127.0.0.1:3001/?workspace=projects. Final original-hash, source receipt and
task/gate equality checks are in `finalization.json` in the evidence directory.

Additional exact commands (exit 0):

```sh
python3 -m unittest discover -s tests -p test_state.py -v
python3 -m unittest discover -s tests -p test_dependencies.py -v
python3 scripts/check_status.py
git diff --check
docker compose ps --format '{{.Service}} {{.State}} {{.Health}}'
python3 .artifacts/human-exposure-2026-12-12/finalize.py
```

Lasting changes are this evidence report, ADR0048, the proposed engineering scope
and follow-on inventory, the roadmap recovery note, task/session/continuation
checkpoint and local evidence. AGENTS, source code, APIs, UI components, applied
migrations, scientific decisions, project datasets, configuration/credentials,
volumes and release archives are preserved. No commit or external publication.

No new production population API/UI/facility/export, alignment, authorization,
scientific-restriction or REAL/SYNTHETIC acceptance is claimed. Existing acceptance
is retained. Comprehensive feature acceptance/performance remain deferred.

## Deferred work and exact continuation

P0–P6/R0–R6 completed, both trials reverted. Original <=3000 ms hydration target
unmet. Retained R6 baseline 3572.560–4860.146 ms, median 4055.138 ms, is historical;
no benchmark repeated. No optimization or full TH-032 acceptance suite.

Exact next eligible pending task: none identifiable in the current tracker.
Obtain authoritative TH-033–046 definitions or explicit owner choice of the
proposed TH-017 research extension. Reconcile actual phase dependencies, finish
licence applicability and then F2 adapter/verified atomic publication. Do not
repeat completed recovery, successful download or passing unchanged-core tests.
Preserve native candidate SHA256, existing datasets/configuration/applied migrations,
volumes and both archives. No commit or external publication.
