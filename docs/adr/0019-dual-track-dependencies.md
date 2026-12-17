# ADR 0019 — Separate engineering completion from scientific acceptance and release

Date: 2026-12-05. Accepted architectural amendment, explicitly authorized by the
project owner's “ROADMAP AMENDMENT AND ENGINEERING UNBLOCKING” instruction.
This authority approves engineering dependency redesign and continued implementation;
it does not approve comparability, findings, methodology changes or validation.

Previously `depends_on` required the entire predecessor task to be completed.
TH-012 combined a verified exploratory implementation with unresolved five-scene
scientific comparability. This globally blocked TH-014 and every later task despite
research-mode spatial calculations being technically independent of that review.

Retain TH-012, all original acceptance strings, evidence and blocked parent state.
Split its gates into TH-012-E (engineering implementation/technical verification),
TH-012-S (scientific comparability and qualified review) and TH-012-V (independent
scientific validation). Parent completion requires E and S. V remains a separate
release prerequisite; independent validation was not an original TH-012 completion
condition. E completion never satisfies S or V. Genuine matched-reference inference
still requires contemporary evidence and separate approval. Urban-relative analysis
remains the already permitted exploratory alternative. No scientific thresholds change.

Schema 3 adds typed edges with phases IMPLEMENTATION, SCIENTIFIC_EXECUTION and
RELEASE. Types: ENGINEERING, DATA_AVAILABLE, EXPLORATORY_ALLOWED,
SCIENTIFIC_COMPARABILITY, SCIENTIFIC_REVIEW, INDEPENDENT_VALIDATION and
RELEASE_APPROVAL. Keep the original `depends_on` array as an audit trail; every
original edge must still have an implementation edge to its task or owned E gate.
Unmigrated tasks and schema-2 files retain their original strict behavior. No project
management system is replaced. `scripts/amend_dependencies.py` is an idempotent,
explicit migration; `check_status.py` validates types, evidence, ownership, all-phase
cycles and completion gates. The resolver never marks a task complete automatically.

For TH-014–TH-028 `status` reports engineering acceptance, explicitly scoped in each
record. Original functional acceptance remains mandatory. Research execution may
use exploratory real inputs with source dates, support, QA, units, limitations and
lineage intact. Separate scientific execution gates protect calculations requiring
population, geometry/forcing or approved controls; software and missing-input paths
can be implemented independently. Release readiness is always evaluated separately.
The per-task assessment and graph are in ROADMAP_DEPENDENCIES.md.

Backend product states are UNAVAILABLE, EXPLORATORY, SCIENTIFICALLY_REVIEWED and
INDEPENDENTLY_VALIDATED, orthogonal to OBSERVED/ASSOCIATED/MODELLED/SYNTHETIC evidence
classes. A derived product cannot exceed its least accepted input. Current immutable
manifests have no approved scientific attestations: derived products remain
EXPLORATORY. Technical reproduction, owner engineering permission and task completion
cannot promote them. Preserve entire source summaries and manifest hashes in derived
provenance. Backend services permit research inspection and labelled research exports;
scientific/operational release fails closed without applicable comparability, review,
independent-validation and release approvals. No public publication or external
deployment is authorized. Frontend labels are supplementary.

Migration needs no database changes, reingestion, source processing or volume changes.
Existing approvals, private credentials, exact AOI/window, native timestamps, run IDs,
original evidence and completed tasks are preserved. Scientific blocker: no approved
weather/source/representativeness/temporal/antecedent policy and acquisition-level
review for the five observations. Independent validation NOT_PERFORMED; scientific
release approval absent. See TH-012 scientific evidence, retained without rewriting.

This ADR supersedes only the engineering-blocking instructions in prior continuation,
README and ADR0018; their scientific evidence and conclusions remain authoritative.
