# Dual-track architecture amendment — 2026-12-05

Owner authorized roadmap dependency redesign and automatic continuation; scientific
acceptance and release remain unauthorized. ADR 0019 and ROADMAP_DEPENDENCIES.md
record the decision, every remaining task assessment, graph and migration.

Original TH-012 acceptance and evidence are preserved. Engineering evidence was
rechecked using existing successful keys, without acquisition or recomputation:

- `docker compose --profile test build science-worker-test api-test` passed;
  science/worker **75 passed** (4.40 s), one pre-existing deprecation warning;
  unchanged Java target reused its verified build cache.
- `docker compose --profile integration run --rm --no-deps -e THERMA_REAL_HOTSPOTS=1
  -e WORKSPACE_API_URL=http://web/api/v1 --entrypoint python integration check_hotspots.py`
  passed **3**, **1 manual retry skip** (0.855 s). Existing run, attempt 2, reused.
- `python3 -m unittest discover -s tests -v` passed **15** (0.169 s), including
  seven new migration/type/evidence/legacy/cycle/bypass/parent-completion tests.
- `python3 scripts/assess_comparability.py --report .artifacts/dual-track/comparability-replay.json`
  replayed existing retained evidence without provider requests.
- `THERMA_REAL_COMPARABILITY_EVIDENCE=1 python3 -m unittest discover -s tests/integration
  -p check_comparability_evidence.py -v` passed **3**. The immutable historical report
  still describes pre-amendment eligibility; the scheduler now owns current eligibility.

Read-only preservation snapshots `.artifacts/dual-track/before.json` and
`counts-before.json`: original thermal/vegetation hash 15261278f5f850a52fdee715163acccf,
hotspot cells e19fee365c95f7420c48f33b7d5e6f37, components
c4c9c2484b06a2726c39abaa1e1d9c9e, acquired sources
5de6c06d891ee0179c60527648f3f63c, approval 725eb54b70aea8485d8e2c65f96d99d2,
all V1–V9 original checksums. Original accepted LST708, NDVI699, classified historical
cover708 cells, exploratory persistence708/five dates, components3/13 cells,
urban objects5048 with original hash c418c0f5950cac8203fef7fc53bfc229.
Full raw weather evidence replay verifies324 station reports and840 hourly values.
First diagnostic count SELECT used nonexistent `lst_c`; failed read-only, corrected
to existing `value` after schema inspection. No database write from that query.

Additional policy/backend/integration/browser checks and final preservation verification
are recorded below as they execute. No scientific status promotion is authorized.

`docker compose build api-test` passed **15 Java tests** including downstream
limitation retention, no manifest-driven scientific promotion, unavailable inputs
and backend release denial. TH-012-E marked COMPLETED with this and existing evidence;
TH-012-S remains BLOCKED, V NOT_PERFORMED and parent BLOCKED. TH-014 is eligible and
was marked in_progress using the existing atomic updater.

Final amendment coverage: Java16,scienceAPI25,tiles8,worker/science75,frontend29,
repository15; real context4, retained hotspots3/1manualskip, tiles2,vegetation2;
combined original/new browser30/30. Source limitations and no silent promotion
are tested in unit and actual backend integration requests. Backend rejects both
restricted purposes with409 even with client-supplied status. Real-data original
hashes, exact counts, native weather evidence324/840, approvals and V1–V9 compare
identical after browser completion; zero active jobs. Smoke/contracts/AOI/diff pass.
Full exact commands, results and retained failure corrections are in TH-014.md.

Architecture files: scripts/check_status.py,amend_dependencies.py; schema3
TASK_STATUS.json; tests/test_dependencies.py and legacy test_state.py fixture;
AGENTS.md,ROADMAP_DEPENDENCIES.md,IMPLEMENTATION_ROADMAP.md,ADR0019,session/continuation;
dated notices in preserved TH-012/TH-013 reports. Backend product policy and its
unit/integration enforcement are shared with TH-014. No original acceptance or
completed task status was removed. Historical comparability JSON remains unchanged.

Automatic continuation completed TH-015 research engineering: Java16,frontend31,
repository15,realprofile2(all3components),contextregression4,combinedbrowser33/33
(1.6min). See TH-015.md for exact commands and preserved-source arithmetic checks.
Final original row/migration/approval fingerprints and708LST/699NDVI/708persistence/
3components13cells/5048objects counts equal baseline;weather324/840 retained.
Backend source dates/limits and restricted-release409 verified in actual requests.

TH-016 was started automatically next. Only an unpublished evidence/missing-data
foundation is implemented so far; it is not completed and has no public route.
See TH-016-progress.md for the exact active continuation and remaining acceptance.
The old TH-012 blocker text is archived in pre_amendment_blockers; its current
blocker reason now explicitly permits engineering through E under ADR0019. Original
scientific evidence, scientific conditions and all previous history remain intact.

Additional changed files for continuation: HeatProfileController.java,HeatProfile.tsx,
its component/browser tests,SpatialContext child integration/unit isolation,
check_heat_profile.py,ADR0021 and associated contracts/docs/task/session updates;
HeatDiagnosis.java,HeatDiagnosisTest.java and TH-016-progress.md foundation only.

Final TH-016 foundation build:19/19 Java tests passed,3 new. No diagnosis endpoint
or runtime publication. Final repository15, contract freshness/diff and9 healthy
services confirmed. Stop reason: session execution limit, not pending scientific
review. TH-016 stays in_progress; TH-017 independently ready after reconciliation.
