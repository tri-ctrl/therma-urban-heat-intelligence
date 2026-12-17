# TH-012-S automatable resolution — execution evidence

Date: 2026-12-05. Automatable protocol/evidence/policy/assessment/sensitivity/review
preparation performed. **TH-012 parent/S remain BLOCKED; policy DRAFT; review
PENDING_REVIEW; TH-012-V NOT_PERFORMED.** Original scientific acceptance and
ADR 0019 dual-track architecture are unchanged. Qualified review is not established
as the sole blocker: source/context adequacy remains unresolved and a tested QA
candidate leaves fewer than five eligible dates.

## Authority and scope

Read AGENTS.md, README.md, SESSION_STATE.md, TASK_STATUS.json, CONTINUATION.md,
ROADMAP_DEPENDENCIES.md, ADR 0019, all requested TH-012 evidence, original A01/A02/A04
and scientific addendum, product/UI requirements and Docker baseline. Relevant
local .agents skills remain absent. Explicit current owner request prioritizes
TH-012-S; TH-016 was reconciled as unfinished unpublished engineering and preserved.
No other roadmap work was started. Existing user changes were not reset or committed.

Completed automatable requirements:

- Verified native metadata, exact five acquisition timestamps, five existing LST
  grids/QA lineage, 324 station reports, 840 background values, current reference
  support and immutable original run/source hashes. No successful provider ingestion
  or production job was repeated.
- Verified nine peer-reviewed publication identities/DOIs plus official USGS,
  NOAA and NASA documentation. The reference register distinguishes product pages,
  published findings and local proposed assumptions. One candidate DOI was rejected
  after it resolved to an unrelated CoastalDEM paper; it is not a scientific citation.
- Prepared protocol v1.0 and versioned configurable DRAFT policy, with all requested
  lifecycle/result states. Scientific domain decisions and unsupported tolerances
  remain null. No new production defaults or original acceptance changes.
- Implemented complete-link pair/group checks, scoped metrics, missing-value and
  unit checks, and trusted-review binding of policy/evidence/assessed-metric hashes.
  No trusted approval resolver is enabled. Unapproved/incomplete policies cannot
  authorize acceptance; restricted release stays disabled independently.
- Assessed all five acquisitions and exactly ten unique pairs. Every authoritative
  result is PENDING_REVIEW; candidate outcome INSUFFICIENT_EVIDENCE. Comparable-scene
  count and approved subset remain null with reasons.
- Reproduced the unchanged A02 result and separately evaluated date omission,
  reference halves, all empirical weather-distance breakpoints, hypothetical
  SYNTHETIC perturbations and a native ≥5 km cloud-distance candidate. Original
  published exploratory results were not overwritten.
- Prepared qualified review package, checklist and unsigned approval template,
  using existing project evidence/task/release workflows without a new application.

## Changed files

New `packages/science/comparability_policy.py` and meaningful scientific safety
unit tests; new `scripts/assess_th012_science.py` and
`scripts/assess_th012_native_qa.py`; new retained-byte integration
`tests/integration/check_th012_science.py`. Extended existing Java
`AnalyticalProductPolicyTest.java` with all five forged policy-status cases.
Production Java policy/routes, native A01/A02 math, migrations, UI, source manifests
and original publications are unchanged.

New protocol, policy JSON, reference register, acquisition/sensitivity/review/checklist
reports, three full machine reports, this execution evidence and ADR 0022.
Updated current continuation, existing task/gate evidence and session state atomically.

## Commands and actual results

All commands were run from repository root unless indicated. Full stdout/stderr and
retained intermediate iterations are under `.artifacts/TH-012-S`. The review package
contains complete native-container reproduction commands.

| Exact command or command entry | Actual result | Log |
| --- | --- | --- |
| `PYTHONPATH=packages/science python3 -m unittest discover -s packages/science -p test_comparability_policy.py -v` | 9/9 passed; final 0.005 s | policy-unit-complete.log |
| `docker compose build science-worker-test` | Native pinned image built; 84/84 passed, 4.10 s; one pre-existing Starlette/AnyIO deprecation warning | worker-tests-complete.log |
| `docker compose build api-test` | 20/20 Java tests passed; includes release denial for every policy lifecycle label | api-tests.log |
| `THERMA_REAL_COMPARABILITY_EVIDENCE=1 python3 -m unittest discover -s tests/integration -p check_comparability_evidence.py -v` | 3/3 retained raw-provider replay/provenance tests passed, 0.262 s | evidence-integration.log |
| Native `python -m unittest discover -s tests/integration -p check_th012_science.py -v`, with `THERMA_REAL_SCIENCE_REVIEW=1`, exact Docker command in review package | 4/4 passed, final 28.265 s; exact 5/10 assessment, native QA recomputation from originals, all sensitivities, unchanged original fingerprints | science-integration-release-candidate.log |
| `python3 scripts/assess_th012_science.py --capture-inputs --output docs/validation/TH-012-S` | Existing private source index/5 grids verified idempotently; no provider ingestion | input-capture-final.log |
| Native `python scripts/assess_th012_science.py --output docs/validation/TH-012-S`, exact Docker command in review package | Offline final report replay equal; five acquisitions, ten pairs, 324/840 records, no acceptance | assessment-release-candidate.log |
| Native `python scripts/assess_th012_native_qa.py --capture --output docs/validation/TH-012-S/native-qa-assessment.json`, exact Compose command in review package | 30 retained originals / 511,893,730 bytes verified; separate new QA candidate generated | native-qa.log |
| Native `python scripts/assess_th012_native_qa.py --recompute --output docs/validation/TH-012-S/native-qa-assessment.json`, exact Docker command in review package | Offline native QA recomputation matched receipts; separately exercised again by final four-test integration | native-qa-offline-recompute.log |
| `docker compose --profile integration run --rm --no-deps -e THERMA_REAL_CONTEXT=1 -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_spatial_context.py` | 4/4 passed, 9.826 s; real geometry/provenance and backend restricted-release rejection | context-regression.log |
| `docker compose --profile integration run --rm --no-deps -e THERMA_REAL_PROFILE=1 -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_heat_profile.py` | 2/2 passed, 1.203 s; all existing components/dates/source lineage | profile-regression.log |
| `make check` | 15/15 repository tests and Compose validation passed; final state rerun recorded below | repository-check.log |
| `git diff --check` and `python3 scripts/check_status.py` | Passed during implementation; final results below | task/tool output |

The 9 new policy tests are included in the 84 worker tests; do not sum these as
independent test sets. No browser rerun, full isolated outage suite, independent
scientific validation or external CI execution is claimed. The slice adds no UI,
production route, database schema or service dependency change.

Initial issues and corrections were retained rather than hidden:

- A supplemental read-only preservation query initially named nonexistent urban
  source columns. PostgreSQL rejected it without mutation. Reused the established
  `ORDER BY run_id,id` fingerprint and `ON_ERROR_STOP=1`; final comparisons passed.
- A first capture-mode CLI also proceeded into assessment generation. The immutable
  output guard rejected a host/native floating-point-sum discrepancy before any
  result replacement. Capture mode now returns after its read-only work. Final
  assessment uses preserved source coverage, independently checks `math.fsum` area
  agreement to a floating-point tolerance, and is byte-identical on host Python 3.9
  and pinned native Python 3.12. No scientific coverage criterion was changed.
- Additional trust checks bind assessed metrics as well as source/policy hashes;
  forged/mismatched metric digests and boolean-as-integer inputs cannot pass.
  Intermediate new research reports are retained in iteration-1/iteration-2; they
  were never published. Final automated replays use only the final reviewed code.

## Preservation

Executed before/after:

```sh
docker compose exec -T postgres psql -U therma -d therma -At < .artifacts/TH-013/capture-preserved.sql > .artifacts/TH-012-S/before.json
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U therma -d therma -Atq < .artifacts/TH-013/capture-preserved.sql > .artifacts/TH-012-S/after.json
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U therma -d therma -Atq < .artifacts/TH-012-S/extended-preservation.sql > .artifacts/TH-012-S/extended-preservation-after.json
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U therma -d therma -Atq < .artifacts/dual-track/counts.sql > .artifacts/TH-012-S/counts-current.json
```

Parsed before/after equality passed for V1–V9 migration checksums, all thermal/
vegetation rows, hotspot cells/components, acquisition metadata and approvals.
Extended before/after checks preserve complete run-artifact and urban-object hashes.
Current exact counts equal the retained dual-track checkpoint: original accepted
LST 708, NDVI 699, historical cover 708, persistence 708/all five dates,
three components/13 cells, 5,048 urban objects with hash
`c418c0f5950cac8203fef7fc53bfc229`. Zero active jobs. SHA-256 checks of every original
scientific-blocker bundle file, original multi-scene input, published A02 checkpoint,
AOI approval and migration files are unchanged.

No database migration, original write, credential/configuration change, volume
removal, production job resubmission, runtime replacement, provider request for new
observations, commit or external publication. The temporary Compose QA process
reused existing service credentials internally for private reads; no credentials or
signed URLs were exported. All nine THERMA development services remained healthy.

## Final artifact identity

The policy content digest is a canonical JSON digest; file digests below hash exact
UTF-8 bytes. Human approval must bind finalized policy/evidence/metric digests,
not a similarly named file. These digests are audit identity, not approval.

| Artifact | Exact file SHA-256 |
| --- | --- |
| docs/science/policies/therma-comparability-v1.0.0.json | `91c59b14f14dafc5f6afe54cab8935d6135edc8545568457c56fc2a34d0e19ff` |
| docs/science/references-v1.0.0.json | `0e01e6ff53b0d2d02601d1335e03e8183df7b54756380bbaa7f8c1bc1f064245` |
| docs/validation/TH-012-S/acquisition-assessment.json | `7ed2b69e8c026cd2f119bbbfc7495e71696903c0b01e9e1d12d3e4769c589ea4` |
| docs/validation/TH-012-S/sensitivity-analysis.json | `fef8b70371d296bd18fc6d0902ed8bf4181dff684d6e7ab0e1dd87c59a14b841` |
| docs/validation/TH-012-S/native-qa-assessment.json | `8fecbbb04ea0cf248125fa94e488919cfa071cec317e31618d4146a250ab366a` |

## Remaining decisions and evidence

The owner designates a qualified reviewer and authorizes any scientific-method or
source/scope change. The reviewer must finalize justified source/QA/time/solar/
weather/antecedent/reference/uncertainty rules, decide whether current evidence is
adequate, and decide every acquisition/pair/group. Station metadata, antecedent
conditions and physical contemporary reference stability are unresolved; genuine
matched nonurban inference additionally needs contemporary matching evidence and
approval. If the reviewed policy excludes dates, more qualifying observations are
needed to satisfy the unchanged ≥5 rule. ERA5/NCM access is conditional on the
reviewed source decision. Independent validation remains a separate absent release
input. Review is therefore not established as the only blocker.

See the explicit unsigned template in TH-012-S-review-checklist.md. No legitimate
approval evidence exists in this package. TH-012-S must not be marked completed.

## Final state verification after atomic reconciliation

`make check` passed again: 15/15 repository tests in 0.356 s plus Compose
validation (`.artifacts/TH-012-S/repository-check-final.log`).
`python3 -O scripts/check_status.py` and `git diff --check` passed. Task state:
completed14, blocked1, in_progress1, pending12; active TH-016 preserved.
TH-017 is dependency-ready but must follow reconciliation of TH-016; this request
did not start either task. All original TH-012 acceptance strings are identical.
Parent/S remain BLOCKED, E COMPLETED, V NOT_PERFORMED.

Final read-only `after-final.json` and `extended-preservation-final.json` equal
their baseline snapshots. All original source/migration/file fingerprints match.
All review Markdown links and JSON artifacts passed validation; host/native report
bytes match exactly. Compose reports nine healthy development services.
No qualified review or independent validation evidence was created or implied.
