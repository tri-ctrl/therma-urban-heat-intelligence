> 2026-12-05 owner-authorized roadmap amendment: [ADR 0019](../adr/0019-dual-track-dependencies.md)
> separates engineering eligibility from scientific acceptance. TH-012-E is COMPLETED;
> parent/TH-012-S remain BLOCKED and TH-012-V NOT_PERFORMED. The eligibility statements
> below describe the preserved pre-amendment checkpoint. Scientific conclusions and
> original evidence remain unchanged; current scheduling uses TASK_STATUS.json.

# TH-012 scientific blocker investigation — 2026-12-05

Outcome: **TH-012 remains BLOCKED; TH-014 must not start.** The missing evidence
was investigated and a reproducible acquisition-level weather evidence bundle was
obtained. Scientific comparability has not been approved. No scientific acceptance
criterion, threshold, study boundary, publication label or existing result changed.
See [acquisition evidence](TH-012-comparability-evidence.md), its
[machine-readable report](TH-012-comparability-evidence.json) and [ADR 0018](../adr/0018-acquisition-comparability-evidence.md).

## Authority and exact acceptance

Read AGENTS.md, README.md, SESSION_STATE.md, CONTINUATION.md, TASK_STATUS.json,
TH-012/TH-013 validation, the approved implementation roadmap, product/UI requirements,
03-science.md A01/A02/A04 and publication gates, SCIENCE_2.0_ADDENDUM.md, 04-data.md,
architecture, Docker development baseline and ADRs 0015–0017. Relevant `.agents`
skill files are absent from this checkout and the searched project ancestors.
Existing user changes were preserved. No interrupted implementation task existed;
TH-012 was temporarily marked in_progress only for this authorized investigation.

The roadmap and task JSON specify:

1. Matched-reference and persistence tests, including missing and negative values.
2. At least five real **comparable** scenes, otherwise blocked.
3. Relevant passing automated tests, exact commands/results and persistent state.

A02 requires a fixed grid; season, acquisition/solar-hour and sensor grouping;
per-scene median reference; at least 30 reference cells and 70% valid reference
area; at least five observations/dates for persistence. It permits the explicitly
labelled urban-relative median alternative. Its defaults of 3 K anomaly, 0.6
persistence, eight-neighbour connectivity, three-cell components and date-block
bootstrap remain unchanged. These defaults do **not** define acceptable weather
differences or approve a contemporary nonurban reference.

| Acceptance / gate | Current evidence | Decision |
| --- | --- | --- |
| Missing/negative/reference/persistence mathematics | Existing A02 tests plus an explicit synthetic matched-reference negative/missing/insufficient-reference regression; all 75 worker/science tests passed | Technical criterion satisfied; fixtures are not real reference approval |
| At least five real distinct observations | Five native-MTL/STAC/source-manifest identities and exact acquisition times verified | Satisfied |
| Technical comparability | Same Landsat 9 OLI/TIRS, path 160/row 43, summer 2023, acquisition hour and exact fixed grid; 79.2092679% accepted AOI area each | Established only at this technical level |
| At least five scientifically comparable scenes | Real weather retrieved, but no approved weather variables/tolerances, temporal support, station representativeness, grouping/exclusion rule or acquisition-level scientific decision | **Unsatisfied**; comparable-scene count is null, not five or zero |
| Actual approved nonurban matched reference | No contemporary matching evidence or approval | Unsatisfied for genuine matched-reference use; A02's urban-relative alternative remains available |
| Commands, tests, evidence and state | Recorded here and in the evidence bundle; final repository checks recorded below | Satisfied for this investigation; does not close scientific gate |

## Review versus independent validation

The persisted scientific gate requires reviewer-supported comparability evidence.
ADR 0015 separately requires scientific approval for genuine matched references.
Choosing missing scientific matching rules and deciding their applicability cannot
be automated from the existing requirements. A qualified project scientist/reviewer
must document the rules and assess the actual dates. A project owner must authorize
any changed scientific method, reference scope or roadmap acceptance.

There is **no express TH-012 requirement for a third-party external reviewer,
external-agency endorsement or completed independent scientific LST validation**.
The review requirement must not be exaggerated into one. Independent comparison
with a suitable time/footprint-matched LST reference is a separate operational
publication/release gate in 03-science.md; TH-025 is later in the dependency graph.
It has NOT_PERFORMED status. Station air temperature cannot validate surface LST.
Technical source reproduction and the new integration tests are not independent
scientific validation. Review remains PENDING.

## Root cause and disposition

| Gap | Before investigation | Actual progress | Remaining action |
| --- | --- | --- | --- |
| Acquisition conditions | Only published sensor/date/hour grouping | Recovered checksum-verified native MTL/STAC times, solar angles and scene clouds for all five dates | Scientist reviews whether conditions support grouping |
| Station weather observations | No retained acquisition-linked evidence | Ten station-day responses, 324 source reports across Al Bateen and Abu Dhabi International; source QC and duplicates retained | Review site/instrument metadata, coastal representativeness and allowable temporal alignment |
| Coarse hourly context | No retained acquisition-linked evidence | Five NASA POWER days, seven variables, 840 hourly values with units/source grids; supplementary context only | Decide scientific admissibility; this is not a silent replacement for ERA5-Land |
| ERA5-Land / ERA5 | Candidate access unverified | Download pages HTTP 200; actual anonymous numerical retrieval requests both HTTP 401 | Owner supplies an authorized local CDS credential reference and accepts dataset terms manually if this source is required; never paste a token into chat |
| Direct UAE NCM archive | No confirmed access | Public website HTTP 200; no direct historical archive/API series or licence obtained | Owner requests QC, instrument heights, siting/history, radiation and permitted use if required by the scientific method |
| True matched surface | Historical WorldCover and one-date NDVI only | Existing fixed urban-relative reference evaluated; sufficient numerical support confirmed | Contemporary matching evidence and approval are required only if genuine matched-reference inference is selected |
| Weather similarity rule | Not specified | Confirmed absent in roadmap/A02/A04/ADRs | Qualified reviewer proposes a versioned rule; owner approves it before classification, with no invented tolerances |
| Independent LST validation | NOT_PERFORMED | No independent matched LST or radiometer evidence obtained | Remains a later operational-publication gate; do not relabel |

No unresolved Docker/runtime/engineering defect prevents reading the five existing
observations. The new evidence capability works locally. CDS authentication is a
source-access blocker, and the NOAA CSV routes returning HTML are a provider-route
problem with a verified public-service alternative. Neither explains nor resolves
the outstanding scientific rule/review decision. More engineering cannot select
scientific tolerances on the reviewer's behalf.

## Reference suitability using existing data

The fixed 708 full, valid 100 m cells use per-scene medians and the exact same grid.
All five have 708 valid reference cells, 100% reference validity and 79.2092679%
accepted AOI area, exceeding the existing numerical defaults. This establishes
the urban-relative alternative's numerical support and spatial consistency.
It does not establish a nonurban/coastal-desert baseline or matched surface types.

WorldCover v200 is a **2021** classification. It cannot establish 2023 surface type
or absence of development. The retained Sentinel NDVI observation is 2023-09-30;
it is 118, 102, 38, 22 and 6 days after the respective thermal acquisitions. Only
the last falls within the existing 15-day optical temporal default, and NDVI alone
is neither a validated current land-cover classification nor canopy fraction.
There is no approved contemporaneous reference membership inventory, elevation or
coastal-distance matching assessment. OSM's 2026 snapshot is current-map context
with unknown completeness and false historical alignment, not a thermal reference.

A genuine matched reference needs observation-date-appropriate land-cover evidence,
source QA, elevation and coastal-distance covariates, consistent same-acquisition
thermal footprints and an approved selection/matching rule. The current approved
AOI is not permission to invent an external rural/desert reference area. Any needed
scope expansion requires separate owner approval. No such expansion was attempted.

## Required human decisions and exact continuation

1. The project owner designates a qualified scientific reviewer. The reviewer records
   the acquisition comparability method: accepted source(s), station representativeness,
   variables, QC handling, time support/tolerance, treatment of duplicate reports,
   solar/acquisition conditions and any antecedent-condition window. Where numerical
   tolerances are necessary, they need a scientific rationale and versioned approval;
   none was invented in this work.
2. If ERA5-Land is required, the owner completes CDS account/terms setup outside
   chat and provides the approved credential reference or licensed export. If direct
   NCM records are required, the owner requests them with QC, siting, height,
   coverage and usage terms. No message/request was sent to either provider.
3. Review the retained acquisition evidence under that approved rule. Record each
   qualifying/excluded date, limitations, reviewer identity, date and decision.
   Do not assume all five will qualify; fewer than five means TH-012 stays blocked
   and any additional acquisition must meet the unchanged approved study and method.
4. Continue the already permitted URBAN_RELATIVE alternative with clear labels,
   or separately approve and evidence genuine matched-reference selection. An
   exploratory-only roadmap acceptance revision would be an explicit owner decision;
   it has not been requested, granted or applied here.
5. Evaluate all TH-012 criteria against the signed/recorded scientific evidence.
   Only if satisfied, atomically complete TH-012 and select TH-014 as the next
   dependency-ready task. Keep review/validation/publication labels truthful and
   preserve the immutable existing A02 result; changed analyses need a new run.

At this checkpoint, no eligible pending task remains. The automatic stop is the
scientific/dependency gate, not a manual CONTINUE requirement.

## Implementation, commands and actual results

New files: `packages/science/comparability_evidence.py`, its unit tests,
`scripts/assess_comparability.py`, `tests/integration/check_comparability_evidence.py`,
ADR 0018 and the two requested validation reports plus machine-readable JSON.
Added one synthetic reference regression to `packages/science/test_hotspots.py`.
No production controller, worker job behavior, API contract, migration or UI changed.

Logs and original response receipts are in `.artifacts/TH-012/scientific-blocker`.
Receipts contain exact anonymous request URLs/bodies, HTTP status, retrieval time,
content type, original byte sizes and SHA-256. All raw bodies remain local. Probe
requests and their limitations are explained in the acquisition-evidence report.

```sh
docker compose exec -T postgres psql -U therma -d therma -At < .artifacts/TH-013/capture-preserved.sql > .artifacts/TH-012/scientific-blocker/before.json
python3 scripts/assess_comparability.py --capture-sources --fetch --report .artifacts/TH-012/scientific-blocker/comparability.json
PYTHONPATH=packages/science python3 -m unittest discover -s packages/science -p test_comparability_evidence.py -v
docker compose build science-worker-test
python3 scripts/assess_comparability.py --report docs/validation/TH-012-comparability-evidence.json
THERMA_REAL_COMPARABILITY_EVIDENCE=1 python3 -m unittest discover -s tests/integration -p check_comparability_evidence.py -v
python3 scripts/assess_comparability.py --report .artifacts/TH-012/scientific-blocker/final-comparability.json
python3 scripts/assess_comparability.py --report .artifacts/TH-012/scientific-blocker/offline-replay.json
make check
make smoke
npm --prefix packages/contracts run check
python3 scripts/approve_al_reem.py
python3 -O scripts/check_status.py
git diff --check
git diff --exit-code -- prototype/index.html infrastructure/seaweedfs/s3.json
docker compose exec -T postgres psql -U therma -d therma -At < .artifacts/TH-013/capture-preserved.sql > .artifacts/TH-012/scientific-blocker/after.json
```

Actual final results: new host unit suite **10/10**; native Python 3.12 worker/science
test-image build **75/75** (5.00 s; existing Starlette/AnyIO deprecation warning);
real retained-byte integration **3/3** (0.198 s on its first final-report run).
The latter reproduces the entire report twice offline, checks ten original hashes,
all five native timestamps, actual station/model evidence and failed-route exclusion.
It makes no provider requests or database writes. No browser rerun was necessary:
the previous 27/27 checks are prior TH-013 evidence, not newly claimed results.

First attempts were retained: source capture initially expected a nonexistent
manifest `projectId`; corrected validation to the actual persisted AOI/hash schema.
Host Python 3.9 rejected the native seven-digit fraction while Python 3.12 supports
it; datetime comparison now explicitly truncates to microseconds while preserving
the complete native string. The first unit run had 9 pass/1 error; final 10 passed.
No original metadata was edited to resolve these failures. Initial reports were
archived before adding the final published-summary and access-probe evidence.
The final machine report and local report were replaced atomically using the
existing `scripts/update_state.py` atomic-write helper; immutable earlier copies
remain in the bundle. Task JSON/session updates use that helper's `update` function.

Final `make check` passed **8/8** and Compose validation; `make smoke`, contract
freshness, exact AOI approval verification, diff/prototype/storage checks and
explicit new-file whitespace checks passed. Offline replay is byte-identical to
the final JSON report. Read-only before/after migration and row hashes match for
thermal/vegetation, hotspot cells/components, acquisitions and approvals; all
**5,048** urban object rows/count/hash are unchanged. Exact fingerprints are in
the acquisition-evidence report. Nine development services remain healthy; zero
active jobs. Final task audit: completed12, blocked1, pending15, in_progress0;
Ready none; Reconcile none. No source ingestion,
A01, NDVI, A02 or urban-object production job was repeated. No credentials, database
configuration, existing rows, Docker volumes or original publication were changed;
no commit, external publication, spending or provider contact occurred.
