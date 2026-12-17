# Dual-track roadmap dependencies

Owner-authorized amendment: [ADR 0019](adr/0019-dual-track-dependencies.md).
Original acceptance, scope and `depends_on` audit arrays are unchanged. Task completion
for TH-014–TH-028 means engineering acceptance in research mode. It does not mean
scientific acceptance or release. The TH-012 parent remains blocked on S.

E = engineering completion; D = real data available; X = exploratory use allowed;
C = scientific comparability; S = qualified scientific review; V = independent
validation; R = release approval. All remaining tasks require X for research use and
C/S/V/R before scientific or operational release. Actual inputs must also pass each
algorithm's scope/QA/input checks. A typed graph is a scheduler, not scientific proof.

| Task | Engineering prerequisites | Required real data / scientific inputs | Research implementation and scientific execution | Release / independent validation / genuine blocker |
|---|---|---|---|---|
| TH-014 | TH-012-E, TH-013; D hotspots/objects | Published components, approved metric AOI, retained OSM | Eligible: 100/300/500 m buffers, clipping, deduplication, coverage. Carry weather uncertainty, 2026 OSM vintage/completeness | C/S/V/R; no engineering blocker. Historical alignment and outside-AOI context cannot be invented |
| TH-015 | TH-010, TH-011, TH-014; D thermal/vegetation | Selected real hotspot, source LST/NDVI dates, historical WorldCover, context | Eligible after E14. Descriptive profile only; mismatched dates and null canopy explicit | C/S/V/R; no new data required for descriptive profile |
| TH-016 | TH-015 | Profile evidence, coverage and dates | Evidence-based ASSOCIATED summaries and missing-data paths; no causal driver attribution. Predictive model requires appropriate held-out evidence | C/S/V/R plus applicable model evaluation; no engineering blocker after E15 |
| TH-017 | TH-014, TH-015 | OSM facilities; population-count raster if supplied with licence and semantics | Facility counts and conservation software eligible; actual population calculation unavailable without real population grid. Occupancy unknown | C/S/V/R; missing population blocks population execution, not facility/context implementation |
| TH-018 | TH-015, TH-016, TH-017 | All actual result lineage, limitations and missing inputs | Eligible after E prerequisites; unavailable findings remain unavailable | C/S/V/R; no independent implementation blocker |
| TH-019 | TH-016, TH-017, TH-018 | Versioned rules, observed context, constraint evidence | Candidate screening only, required checks and assumptions explicit. Missing constraints prevent feasibility claims | C/S/V/R and applicable rule/scientific review; no authoritative policy recommendations |
| TH-020 | TH-019, TH-003 | Selected AOI, candidate and editable intervention geometry | Eligible canvas and explicit-run interaction; no fabricated response | C/S/V/R; no independent implementation blocker |
| TH-021 | TH-020, TH-008 | Time/location, appropriate heights/DSM, geometry, optical/forcing assumptions | Solar fixtures and missing-height/low-sun paths eligible. Actual shadow calculation requires adequate geometry and forcing | C/S/V/R plus shadow comparison; current adequate height/forcing inputs unavailable |
| TH-022 | TH-021 | Baseline/proposal geometry, actual assumed unit costs/date/source | Coverage/overlap and transparent assumed-cost software eligible; missing costs null; uncalibrated temperature deltas disabled | C/S/V/R and applicable scenario review; missing height/cost evidence blocks corresponding actual outputs |
| TH-023 | TH-019, TH-022 | Candidate metrics, fixed bounds, weights, missing policy | Deterministic MCDA and sensitivity software eligible; missing mandatory real metrics => unranked, no silent renormalization | C/S/V/R; real ranking requires adequate inputs, never medical/personal risk |
| TH-024 | TH-018, TH-008 | Real treated/control before-after series, comparability and pre-trend/confounding review | DiD fixture −4.5 K and insufficient-control workflow eligible; actual impact unavailable without approved controls | C/S/V/R and approved matched controls; real control evidence unavailable |
| TH-025 | TH-023, TH-024 | Reproducible results; suitable independent comparisons where available | Validation harness and documented unmet gates eligible. Test success cannot become independent validation | C/S/V/R; real independent reference absent, record NOT_PERFORMED |
| TH-026 | TH-023, TH-024 | Local stack and representative retained inputs | Performance/security/accessibility measurements eligible in research mode | C/S/V/R for restricted release; no independent implementation blocker |
| TH-027 | TH-025, TH-026 | Actual evidence and demo content | Labelled research exports and isolated synthetic demo eligible; government-authoritative release prohibited | C/S/V/R, export backend authorization; no scientific acceptance inferred from a demo |
| TH-028 | TH-027 | Reproducible local installation and documented limitations | Local research packaging and installation tests eligible; external publication separate authorization | C/S/V/R plus owner deployment authorization; no scientific/operational release authorized |

```mermaid
flowchart TD
  T9[TH-009] --> E12[TH-012-E engineering]
  T10[TH-010] --> E12
  E12 --> T14[TH-014 research context]
  T13[TH-013 objects] --> T14
  T10 --> T15[TH-015 profile]
  T11[TH-011 vegetation] --> T15
  T14 --> T15
  T15 --> T16[TH-016 diagnosis]
  T14 --> T17[TH-017 exposure]
  T15 --> T17
  T15 --> T18[TH-018 evidence]
  T16 --> T18
  T17 --> T18
  T16 --> T19[TH-019 rules]
  T17 --> T19
  T18 --> T19
  T19 --> T20[TH-020 canvas]
  T3[TH-003] --> T20
  T20 --> T21[TH-021 solar]
  T8[TH-008 jobs] --> T21
  T21 --> T22[TH-022 scenarios]
  T19 --> T23[TH-023 priority]
  T22 --> T23
  T18 --> T24[TH-024 impact]
  T8 --> T24
  T23 --> T25[TH-025 validation harness]
  T24 --> T25
  T23 --> T26[TH-026 quality]
  T24 --> T26
  T25 --> T27[TH-027 research reports]
  T26 --> T27
  T27 --> T28[TH-028 local research package]
  S12[TH-012-S BLOCKED] -. comparability and review .-> R[Scientific / operational release BLOCKED]
  V12[TH-012-V NOT_PERFORMED] -. independent validation .-> R
  Approval[RELEASE_APPROVAL absent] -.-> R
  E12 --> Parent[TH-012 parent]
  S12 --> Parent
  Population[Population unavailable] -. execution only .-> T17
  Heights[Height / forcing unavailable] -. execution only .-> T21
  Controls[Approved controls unavailable] -. execution only .-> T24
```

The graph retains every original functional prerequisite. D and X edges and all
release edges are authoritative in TASK_STATUS.json; dashed execution edges apply
to the named scientific calculation, not to unrelated software paths. Legacy schema 2
is still accepted and strict. Schema 3 rejects removal of original engineering
prerequisites, type mismatches, unknown targets, cycles across any phases and parent
completion with unsatisfied completion gates. See tests/test_dependencies.py.

## THERMA 3.0 GIS extension — owner authorized 2026-12-06

TH-028 → TH-029 (shared study and connected map) → TH-030 (cold reliability) → TH-031 (advanced GIS) → TH-032 (intervention/persistence/export/final acceptance). Each also requires RESEARCH-A02 at IMPLEMENTATION. All retain C/S/V/R RELEASE edges. No scientific execution or review is reopened. Missing licensed basemaps block only that configuration; local fallback and independent GIS engineering continue. The original 28 records, acceptance and scientific gates remain preserved. Checkpoints are acceptance evidence inside these four tasks because the current schema validates top-level TH-NNN only. See product/THERMA_3_GIS_REQUIREMENTS.md and validation/GIS_ACCEPTANCE_PLAN.md.

## Owner-approved Concept B execution checkpoints (2026-12-07)

Concept B authority: `design/prototypes/concept-b/index.html`; A/C not selected.
M0 recovery and M1 workspace translation/targeted acceptance are complete within TH-029. Previously
accepted TH-029–031 implementations/evidence remain preserved. TH-032 is in_progress.
M2 maps to TH-030; M3–M7 to TH-031; M8–M10 to TH-032. These are acceptance checkpoints,
not tracker IDs or replacement dependencies. Verify existing work before reopening a
checkpoint. This run stopped after M1; next reconcile completed TH-030 evidence for M2 and skip verified checkpoints. See CONTINUATION.md, validation/TH-029-concept-b.md and ADR0041.

## Human exposure recovery — 2026-12-12

The new owner functional request supersedes previous task-specific STOP directions;
performance optimization remains deferred with the <=3000 ms gap unmet. Completed
TH-029–032 and all original scientific acceptance remain preserved.

This checkout has no TH-033–046 definitions: the schema-3 tracker and repository
state tests contain TH-001–032 only. TH-033/034/035/036 phase dependencies cannot be
reconciled or inferred. No new IDs or edges are created. Await authoritative
definitions or owner choice to track an engineering-only TH-017 extension through
existing GIS integration. This definition blocker does not turn TH-012-S into a
blanket block on independent population engineering allowed by ADR0019.

TH-017's IMPLEMENTATION prerequisites are satisfied; DATA-POPULATION remains
UNAVAILABLE at SCIENTIFIC_EXECUTION pending actual verified scoped publication.
TH-012-E COMPLETED, S BLOCKED, V NOT_PERFORMED, policy DRAFT and all RELEASE edges
are unchanged. Candidate download/coverage checks do not satisfy this data gate.
See ADR0048, validation/HUMAN_EXPOSURE_2026-12-12.md and the concrete proposed scope
in product/HUMAN_EXPOSURE_ENGINEERING_SCOPE.md. F0–F7 are execution checkpoints,
not task IDs. No exact next pending feature task is identifiable without the
missing definitions or explicit existing-task mapping.

### 2026-12-12 owner-approved TH-017 engineering continuation

The owner selected the prepared TH-017 extension and F0–F7 checkpoints; ADR0049
resolves ADR0048's missing-roadmap/tracking blocker without inventing task IDs or
changing original task acceptance. Typed IMPLEMENTATION edges remain satisfied.
DATA-POPULATION becomes available only for the actual authorized local research
publication; this availability fact grants no scientific or release approval.
TH-012-E/S/V and the DRAFT comparability policy remain unchanged. Existing
TH-017 completion history is preserved with a separate engineering_extension record.
Population1.1.0 uses equal-area support; external distribution and scientifically
restricted persistence-based exposure stay disabled. See the existing validation
report and human_exposure_phase checkpoints for exact verified functionality.
