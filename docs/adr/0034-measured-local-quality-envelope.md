# ADR 0034 — Measured local research quality envelope

Date: 2026-12-06. TH-026 engineering, independent of scientific/release acceptance.

Measure existing retained inputs before changing infrastructure. Host MacBookPro18,2,
32GiB/10cores; native aarch64 Docker29.10.1,10CPUs/14790909952bytes allocated.
Use the approved retained Al Reem study, same-origin web/API and an existing
nonempty Landsat display tile. Ten warm sequential samples per endpoint report
all timings and nearest-rank p95; fifteen mixed concurrent requests cover three
users' profile/context/diagnosis/exposure/recommendation reads. No remote ingestion
or original processing runs. Signed tokens remain only in memory.

Warm local measurements met the documented inspection/context/tile targets and
all fifteen concurrent reads succeeded. Upload/archive/format and project/RBAC
regressions passed. Responsive keyboard/axe/selection/missing/error acceptance is
run at1440/1024/390px; browser timing explicitly measures project-shell Sign-in
availability after navigation, not full authenticated study hydration.

TH023's initial cold parallel runs exposed four-connection pool contention and
retryable503s; proposal/audit locking was separately fixed and regression-tested.
The warmed parallel acceptance later passed. Cold scientific workspace hydration,
larger studies and production concurrency have no guaranteed SLA. Retain failures
and document this limitation; do not claim a capacity benchmark from a small local
study. No speculative cache, timeout, credential or Compose configuration change
is justified by the measured warm workload. All scientific/release gates remain.
