# TH-012-S review checklist and unsigned approval template

Status: **PENDING_REVIEW**. All boxes below are intentionally unchecked. They are
reviewer decisions, not software acceptance results. See the
[review package](TH-012-S-review-package.md) and
[draft protocol](../science/THERMA_COMPARABILITY_PROTOCOL.md).

- [ ] Record reviewer identity, affiliation/role, relevant qualifications and any
  conflicts. The owner records who is authorized to make the scientific decision.
- [ ] Confirm exact Al Reem AOI, study window, five actual dates, intended estimand
  and permissible claims. Do not infer a multi-year sample or nonurban SUHI.
- [ ] Decide whether the retained Landsat product/native masks, uncertainty cutoff,
  cloud distance and coverage policy are defensible for these scenes. Address the
  ≥5 km candidate exclusions without selecting for hotspot yield or completion.
- [ ] Approve or reject NOAA/POWER source use, QC/report-duplicate handling and
  station/model representativeness. Establish adequate siting/instrument/height
  metadata or justify the limitations for the narrowly specified claim.
- [ ] Specify required weather variables and temporal support; justify every
  numerical tolerance and solar-geometry criterion. Document local expert choices
  separately from values actually established in the cited literature.
- [ ] Define antecedent wetness/irrigation evidence and window, or explicitly
  justify narrower claims and any scientifically acceptable exemption.
- [ ] Select URBAN_RELATIVE or genuine matched-reference inference. Review physical
  stability and spatial support; the latter inference also requires contemporary
  matching inventory/covariates, separate approval and any needed owner scope change.
- [ ] Address reference sensitivity, retrieval uncertainty/covariance, clear-sky
  sampling, five-date limits and the limited interpretation of bootstrap intervals.
- [ ] Decide each acquisition and all ten pairs; list explicit pass/fail/conditional/
  insufficient outcomes and reasons. Identify complete-link subsets; do not infer
  five-date sufficiency from a smaller favourable group.
- [ ] Fill every required policy decision/value with verified references, local
  applicability and limitations; record exact final policy, evidence and assessment
  digests. Any required-condition waiver must be explicit and scientifically justified.
- [ ] Record owner authorization for scientific-method/source/scope changes. An
  acceptance change requires explicit owner authorization and is not proposed here.
- [ ] Approve, reject or request evidence. Keep S BLOCKED if any original applicable
  acceptance fails; keep V NOT_PERFORMED absent actual independent validation.

## Approval record template — not an approval

Additional targeted decisions (all remain unchecked):

- [ ] Read the [criterion gap matrix](TH-012-S-targeted-evidence.md). Confirm the
  new inventory is discovery evidence and QA-valid AOI coverage remains unknown
  for every unprocessed candidate; review native metadata for the four shortlisted
  examples without accepting mixed sensors, years or paths automatically.
- [ ] Reconcile station coordinate/elevation source differences; require actual
  instrument-height/siting/calibration evidence sufficient for the intended claim.
- [ ] Address absence of summer AA precipitation fields at both stations; select
  antecedent variables/window and necessary source before requesting new series.
- [ ] Define contemporary reference classes/stability and optical time requirements
  before image collection; SCL5 cannot distinguish bare from built surfaces and
  historical WorldCover cannot assign current land cover.
- [ ] Interpret exact component/membership overlap alongside null unsupported-date
  comparisons; method agreement is not statistical confidence or validation.
- [ ] List decisions that must precede thermal/optical/weather collection, and the
  evidence that could lead to rejection. Bind the targeted supplement/report hashes
  in the actual review record. Keep the unsigned template below unsigned.

Complete a new immutable review record; do not edit this template to imply history.
Retain the actual signed or authenticated approval evidence through the existing
project evidence process. A policy label, typed name alone or this agent's report
is not trusted reviewer authentication. No messages to reviewers are sent by this work.

```text
Review record ID:
Decision: APPROVED / REJECTED / REQUEST_EVIDENCE
Reviewer name and institutional identity:
Relevant scientific qualifications and role:
Owner designation/authorization evidence:
Conflicts / independence statement:
Decision timestamp with timezone:
Signed or authenticated original evidence location:
Original approval-evidence SHA-256:

Exact scope: project / AOI version / geometry SHA-256 / window:
Intended claim and reference kind:
Protocol version and SHA-256:
Final reviewed policy version/status and SHA-256:
Evidence SHA-256:
Assessment JSON file SHA-256:
Per-pair assessmentSha256 values approved (or explicit exclusions):
Native QA and sensitivity artifact SHA-256 values:
Source snapshot / normalized provider evidence SHA-256:

Source/QA decision with metadata adequacy and justification:
Station/model representativeness decision:
Temporal/solar criteria, units, support and rationale:
Weather variables/tolerances and verified references:
Antecedent-condition window/evidence or explicit justified limitation:
Reference membership, stability/matching evidence and approval:
Minimum observation and spatial coverage rationale:
Uncertainty/sensitivity interpretation and remaining limitations:
Acquisition decisions (all five IDs, qualify/exclude/conditional/missing, reasons):
Pair decisions (all ten, outcome, reasons, approved assessment digest):
Approved complete-link groups and distinct date counts:
Required additional evidence and rejection criteria:

Owner-approved scientific-method/scope changes, if any:
Original TH-012 applicable criteria satisfied? List evidence for each:
TH-012-S decision and rationale:
TH-012-V: NOT_PERFORMED unless separate actual independent validation exists
Restricted release: NOT AUTHORIZED by this comparability review
```

Signing requires a finalized complete policy. Changing DRAFT to APPROVED or editing
rules changes its hash; review the exact final version and rerun the assessments.
Record the individual assessed metrics' digests, not only source hashes. The
existing server has no trusted attestation registry configured; copying this record
into JSON does not activate approval or restricted release. When legitimate review
is obtained, reconcile the existing typed gates explicitly against original
acceptance and preserve the review artifact. Do not self-approve as a qualified
reviewer or infer independent validation from technical reproduction.
