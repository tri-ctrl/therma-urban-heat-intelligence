# UI/UX specification — retained 2.0 behavior
Design principle: Every hotspot tells a story. Every story leads to an action. Every action must have measurable impact.

## Visual system
Forest #245A46, Sage #739D82, Cloud #F5F7F3, Sand #DC9460, Ink #243B32; white cards, thin borders #DFE6DD. Inter, IBM Plex Mono for data, IBM Plex Sans Arabic later. 12-column Swiss grid, 24 px gutters, 32 px margins, 4/8/16/24/32/48/64 spacing. Desktop map 65%, insight 35%; tablet stack panels; mobile map then questions and insight. Light default, dark optional. Heat palette ordered cool-to-hot; use fixed comparable scale and separate diverging anomaly centered zero. Nodata hatch and text labels. Motion 150–300 ms, reduced motion supported. No decorative heat animation.

## Navigation and screens
| Screen | Layout | Interaction |
|---|---|---|
| Explore / City Overview | KPI bento, heat atlas, timeline | Select AOI, hotspot, date, layer; retain context |
| Understand / Diagnosis | Map + right explanation | Coverage, matched anomaly, nearby objects, evidence drawer |
| Understand / Exposure | Same map + facilities and proxy counts | Filter categories and buffers; unknown occupancy labelled |
| Act / Recommendations | Same map + candidate cards | Explain rule, feasibility, constraints; create scenario |
| Act / Scenario Lab | Map + intervention canvas | Draw geometry, set height/crown/time/cost; run and compare |
| Impact / Priority | Ranked candidates and map | Adjust policy weights, show missing data and sensitivity |
| Impact / Evaluation | Linked before/after map, time chart | Select control and dates, show pending/validated status |
| Data & Science | Catalog, upload wizard, jobs, evidence | Map fields, inspect QA, configure algorithm, review/export |

## Interaction contract
Six question buttons always available in study workspace. Selection persists across questions; switching layers does not reset selection. Heat Lens shows observation date, unit, resolution, QA and evidence. Time Ribbon shows real acquisitions and gaps, no invented interpolation. Evidence Peel links original, QA and derived layers. Intervention Canvas separates editing from explicit run. Decision Story exports evidence and assumptions. Simple/Expert toggle never changes scientific values. Use accessible table/list alternatives to map selection. Keyboard navigation, visible focus, screen-reader announcements, no hover-only actions. Error states include missing credentials, no valid observations, failed tile, partial coverage, unknown height, unavailable comfort model, failed job and insufficient controls. Show synthetic label on all demo views and exports.

## Acceptance
Playwright at 1440, 1024 and 390 px; no horizontal overflow; keyboard workflows, contrast, reduced motion; verify selected AOI persists across six questions; evidence accessible from each finding. Prototype is a standalone schematic design reference, not a real GIS map or a production component library.

## Approved production visual authority — 2026-12-07

Concept B — Urban Planning Studio at `docs/design/prototypes/concept-b/index.html`
supersedes the 2.0 visual palette/layout above. Use its shared CSS/JS and light tokens
in `docs/design/DESIGN_TOKENS.json`: white/neutral surfaces, restrained teal, compact
navigation, dominant full-height map, resizable/collapsible panels and bottom timeline.
Concept A and C are not selected; preserve them only as archived references. One
shared production React/MapLibre UI uses authorized APIs; no prototype fixture data.
All question/navigation, accessibility and scientific contracts above still apply.

## Global Concept B implementation — 2026-12-11

The Concept B authority applies to authentication, project management, REAL studies,
the explicit synthetic demo and all existing analytical/data/system states. Reuse
the shared production components and light tokens. The existing
[global page inventory and component contract](design/UI_UX_SPECIFICATION.md#global-production-page-inventory)
records layout variants, Keycloak theme and acceptance evidence. Historical palette
above is superseded; do not implement a second styling system or copy prototype data.
