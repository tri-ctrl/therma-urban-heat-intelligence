# ADR 0041 — Concept B production authority and bounded recovery

Date: 2026-12-07. Status: accepted by explicit owner instruction.

Concept B — Urban Planning Studio at
`docs/design/prototypes/concept-b/index.html` is the authoritative production
visual/interaction reference. Its shared `workspace.css`, `workspace.js`, light
`docs/design/DESIGN_TOKENS.json` tokens and actual screenshots are supporting assets.
Concept A and C are not selected; preserve their assets as archived references.
Use one existing React/MapLibre workspace, not a prototype replacement or concept
switch. Prototype fixture values/geometries and local geometry algorithms must never
enter production. Actual APIs, fixed scientific domains and release gates prevail.

Recovery found TH-029–031 previously accepted and TH-032 in_progress with implemented
proposals/preferences/exports and incomplete final acceptance. All specifications are
persisted; no missing GIS requirement was found. Relevant `.agents/skills` files are
absent in this checkout/checked ancestors. Do not recreate completed data jobs.

M0–M10 are acceptance checkpoints within original TH-029–032, not new task IDs.
The owner-approved visual requirements make M1 the earliest incomplete checkpoint;
retain previous completion evidence and status for accepted TH-029 engineering and
append Concept B checkpoint evidence. TH-032 remains in_progress. This execution
finishes M0 and M1 only, or stops safely with exact pending acceptance. Later runs
reconcile M2–M9 before selecting any additional work; M10 alone owns final packaging.
No source, scientific acceptance, dependencies, credentials, migrations or volumes
change. TH-012-E COMPLETED; S/parent BLOCKED; V NOT_PERFORMED; policy DRAFT.
