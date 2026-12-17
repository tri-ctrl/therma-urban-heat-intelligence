# TH-012-S qualified scientific review package

Prepared 2026-12-05. **Ready for review; scientific acceptance BLOCKED.** No
reviewer approval or independent validation is supplied. Reviewer expertise should
cover urban climatology, thermal remote sensing or environmental science relevant
to the methods. An outside institution or third-party endorsement is not an
original TH-012 requirement; a legitimately qualified reviewer is required.

## Research question and study

THERMA investigates where observed urban surface temperatures are relatively high
on repeated sampled dates, with evidence and limitations available to planners.
This review concerns acquisition comparability for A02 sampled-date persistence,
not heat warnings, personal exposure, causal drivers, air-temperature cooling or
UTCI. The [draft protocol](../science/THERMA_COMPARABILITY_PROTOCOL.md) defines the
estimand, processing, reference options and limits.

Approved area: exact Al Reem proposal v1; June–September 2023–2026; EPSG:32640
fixed 100 m analysis grid; AOI centroid approximately 24.492787°N, 54.408571°E.
AOI geometry SHA-256
`49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124`.
The five actual observations are June 4, June 20, August 23, September 8 and
September 24 **2023**. No 2024–2026 thermal observation is inferred from the
approved multi-year window. No additional rural reference area is approved.

## Review bundle

The [targeted evidence supplement](TH-012-S-targeted-evidence.md) adds the complete
criterion gap matrix, approved-window acquisition inventory, station metadata and
antecedent findings, contemporary reference availability, exact classification/
component agreement, and collection prerequisites. Read it before requesting more
data. No original policy, pair decision, source grid or published A02 was changed.
Its [execution evidence](TH-012-S-targeted-execution.md) records actual verification.

| Material | Content / required use |
| --- | --- |
| [Protocol v1.0](../science/THERMA_COMPARABILITY_PROTOCOL.md) | Claims, source/QA/time/weather/reference/sample requirements; numerical justification register and verified literature |
| [Policy JSON](../science/policies/therma-comparability-v1.0.0.json) | DRAFT rules; unresolved tolerances and all scientific domain decisions are explicit nulls |
| [Five acquisition profiles and ten-pair matrix](TH-012-S-acquisition-assessment.md) | Exact native times, original runs, station reports/offsets/QC, background evidence, coverage, missing evidence and proposed decisions |
| [Sensitivity report](TH-012-S-sensitivity-analysis.md) | Native QA, date omission, spatial reference support, empirical weather breakpoints and retrieval/reference stress |
| [Checklist and approval template](TH-012-S-review-checklist.md) | Exact reviewer/owner decisions; unsigned approval record template |
| [Reference register](../science/references-v1.0.0.json) | Verified article titles/authors/DOIs and authoritative product URLs; no invented citation |
| [Machine acquisition assessment](TH-012-S/acquisition-assessment.json) | Full profiles, bracket records, hashes, all pair metrics/reasons and group gate |
| [Machine sensitivity](TH-012-S/sensitivity-analysis.json) | Per-cell candidate persistence, exact component membership, complete-link diagnostics |
| [Machine native-QA candidate](TH-012-S/native-qa-assessment.json) | Source-original hashes, separate A01 candidate summaries/grids, insufficient-observation reasons |
| [Original TH-012 evidence](TH-012.md), [original weather evidence](TH-012-comparability-evidence.md) | Preserved original acceptance and source investigation; historical eligibility statements are superseded only by ADR 0019 |

Raw provider responses, metadata originals and source snapshots remain in the
existing ignored local `.artifacts/TH-012/scientific-blocker` bundle. Five verified
published source grids and 30 native originals used for the new QA sensitivity
remain in `.artifacts/TH-012-S`. Review originals through authorized project access;
this package does not publish private storage, signed URLs or credentials.

## Method and verified evidence

The retained A01 pipeline scales Landsat Collection 2 L2SP ST_B10 once using native
metadata, masks original QA, excludes water/mixed AOI boundary cells and aggregates
accepted native delivery pixels by intersected area to the fixed grid. Native
thermal sampling is approximately 100 m; 30 m delivery does not supply independent
30 m thermal detail. All five grids have 708 accepted of 1,055 cells, and
79.20926791133243% accepted AOI area. Missing LST remains null with reasons.

A02 uses a fixed 708-cell urban-relative reference and per-scene median, retaining
negative anomalies. Its inherited exploratory configuration is 3 K anomaly,
five dates, persistence 0.6, eight-neighbour components and three-cell minimum.
Date-block bootstrap uses 200 draws/seed 42. These are existing project conventions;
they are not shown by the literature to be sufficient scientific thresholds for
this AOI. Genuine matched-reference inference requires a contemporary member
inventory, land-cover/elevation/coastal matching and separate scientific approval.

Native MTL/STAC identities and original hashes verify five exact seven-digit UTC
times. The weather bundle reproduces 324 reports from NOAA NCEI ISD Al Bateen
41216099999 and Abu Dhabi International 41217099999, plus five complete NASA POWER
UTC days × seven parameters × 24 hourly values = 840 background values. Station QC,
duplicates, actual offsets and model units/support remain explicit. Weather is
not interpolated. Station air temperature cannot independently validate LST.

POWER is coarse supplementary MODELLED context, not an approved replacement for
A04 ERA5-Land or a 100 m weather field. Source siting/instrument heights,
coastal representativeness, temporal admissibility, antecedent conditions and
scientific tolerances remain unresolved. Anonymous ERA5 retrieval previously
returned 401; no credential or direct licensed NCM series was obtained. Additional
source access is conditional on the reviewed method, not a reason to reingest
already successful data.

## Findings requiring scientific judgment

Every pair passes baseline technical sensor/product/grid/clock/support prefilters.
All ten scientific results remain PENDING_REVIEW, with proposed
INSUFFICIENT_EVIDENCE because scientific tolerances/decisions and required context
are missing. No acquisition or subset is scientifically accepted. Five distinct
observations do not establish five comparable observations.

The native ≥5 km cloud-distance candidate, motivated by Landsat-7 cloud-proximity
literature and explicitly unapproved for Al Reem/Landsat 9, reduces June 4/June 20
coverage to 32.444474%/36.024554%. Only three dates retain the inherited ≥70% scene
coverage. Five-date persistence is then null throughout. The original ≥1 km
published result remains unchanged. The reviewer must decide QA adequacy on
scientific grounds; retaining task completion is not a rationale.

Spatial reference-half stress tests retain five dates and target support but
produce 0–60 hotspot member cells, compared with the published 13 cells in three
components. Solar elevation spans about 11.21° while clock span is only 42.83 s.
Station/background envelopes differ, and June 20 has missing directional evidence.
Empirical one-factor breakpoints cannot establish multi-variable equivalence.
These results make QA, reference choice, solar forcing and sampling material to
interpretation.

Historical WorldCover 2021, one-date September 30 NDVI and a 2026 OSM snapshot do
not establish contemporary reference stability or nonurban matching. No verified
universal Al Reem weather tolerance was found in the literature. The protocol
separates published findings from proposed THERMA assumptions and retains null
limits pending a justified decision.

## Decisions, acceptance and rejection

The reviewer must decide admissible sources and QA, station/model
representativeness, temporal/solar/weather/antecedent rules, reference method and
stability, sample adequacy and uncertainty/claim limitations. Each quantitative
choice needs verified references, local applicability and limitations; a local
expert judgment must be identified as such. Document each scene and all ten pairs,
then any complete-link subgroup. The owner must authorize changes to scientific
method, source substitution, scope or acceptance; no such approval is presumed.

Approve TH-012-S only after the complete policy is legitimately approved, all
original applicable acceptance is satisfied, at least five dates are scientifically
comparable under it, reference requirements are met for the selected inference,
and exact qualified review evidence is recorded. Conditional pair decisions,
missing evidence, a favourable subset with fewer than five, or software tests
cannot close the gate. Reject or defer when any required condition fails; state
the missing/failed criterion and what new evidence would address it.

**Qualified review is not established as the only remaining blocker.** It must
resolve evidence sufficiency, and may require station metadata, antecedent/current
surface evidence, a licensed background source or more qualifying acquisitions.
Genuine matched nonurban use has additional missing data/approval. Independent
validation is separately NOT_PERFORMED; TH-012-V and restricted release are not
closed by qualified review of comparability.

The existing project workflow is documentation/evidence plus typed TASK_STATUS
gates and server-enforced research/release separation. No authenticated scientific
attestation registry currently exists. This package integrates there without a
new application. An unsigned JSON label cannot approve science; production backend
release denial is retained and tested even for forged APPROVED policy labels.

## Reproduction and executed verification

Run from repository root. Native worker test images use pinned existing scientific
dependencies; no new toolchain, ingestion or production job is required. `--network
none` demonstrates offline assessment and recomputation. Container mount syntax
below is for the existing local Docker baseline.

```sh
PYTHONPATH=packages/science python3 -m unittest discover -s packages/science -p test_comparability_policy.py -v
THERMA_REAL_COMPARABILITY_EVIDENCE=1 python3 -m unittest discover -s tests/integration -p check_comparability_evidence.py -v
docker compose build science-worker-test
docker compose build api-test
docker run --rm --network none --memory 768m -v "$PWD:/workspace" -w /workspace -e PYTHONPATH=/workspace/packages/science:/app therma-science-worker-test python scripts/assess_th012_science.py --output docs/validation/TH-012-S
docker run --rm --network none --memory 768m -v "$PWD:/workspace" -w /workspace -e PYTHONPATH=/workspace/packages/science:/app therma-science-worker-test python scripts/assess_th012_native_qa.py --recompute --output docs/validation/TH-012-S/native-qa-assessment.json
docker run --rm --network none --memory 768m -v "$PWD:/workspace" -w /workspace -e PYTHONPATH=/workspace/packages/science:/app -e THERMA_REAL_SCIENCE_REVIEW=1 therma-science-worker-test python -m unittest discover -s tests/integration -p check_th012_science.py -v
docker compose --profile integration run --rm --no-deps -e THERMA_REAL_CONTEXT=1 -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_spatial_context.py
docker compose --profile integration run --rm --no-deps -e THERMA_REAL_PROFILE=1 -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_heat_profile.py
make check
git diff --check
```

The initial new candidate generation alone used the following explicit retained
S3 read. It downloaded no provider data and wrote only unpublished candidate files:

```sh
python3 scripts/assess_th012_science.py --capture-inputs --output docs/validation/TH-012-S
docker compose run --rm --no-deps -v "$PWD:/workspace" -w /workspace -e PYTHONPATH=/workspace/packages/science:/app --entrypoint python science-worker scripts/assess_th012_native_qa.py --capture --output docs/validation/TH-012-S/native-qa-assessment.json
```

Exact final counts, all execution results, artifact checksums and preservation
evidence are recorded in [execution evidence](TH-012-S-execution.md). No browser
rerun is claimed: this slice adds no UI or public application route. No database
migration or runtime restart was required.
