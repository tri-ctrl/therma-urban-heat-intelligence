# THERMA 3.0 — Concept B Urban Planning Studio

Owner-approved production direction, 2026-12-07. Concept B at
`prototypes/concept-b/index.html` is authoritative, together with its shared CSS/JS
and the light semantic tokens. Concept A and Concept C are not selected. The
original prototype behavior below remains a design reference; production uses one
existing React/MapLibre workspace and real authorized APIs. No prototype fixtures
may enter production. Future frontend changes must follow Concept B.

**PROTOTYPE DATA — NOT SCIENTIFIC RESULTS.** All geometry, thermal values, optical
values, observation support and facility identities are deterministic illustrations.
The coordinate frame is a waterfront design setting; it is not observed Al Reem data.

## Shared experience

The map is the primary workspace. Layer management answers what is visible; feature
inspection answers what this place contains; observation selection identifies when;
the intervention canvas records what a planner proposes to investigate. These parts
always act on the same geometry and selection.

One mounted MapLibre canvas survives the workspace switch. Both layouts share the
registry, visibility, opacity, order, selected feature, buffer, thermal/optical dates,
drawn areas and proposal draft. A comparison creates one temporary second canvas
using the same fixtures and layer renderer. No backend is connected.

## Concept B — Urban Planning Studio

A light planning desk uses white surfaces, restrained teal, clear boundaries and
compact Inter typography. The header identifies THERMA, the illustrative study,
workspace mode and research status. The left rail opens layers, search, the accessible
feature table, proposal design and comparison. The left sidebar contains grouped
layers and local basemaps. The right sidebar contains the place-specific inspector.
Both sidebars collapse and resize by pointer or keyboard. Observation controls occupy
a shared bottom ribbon. The exposed map remains the largest individual region.

The default inspector introduces the district and offers three hotspot entries.
Selecting one replaces the overview with its actual fixture footprint, profile,
observation support, associated cells and proximity context. The proposal canvas
supports a name/category, drawing, vertex editing, footprint metrics, local version
saving, exact reopening and geometry comparison. It presents no cooling estimate.

## Archived, not selected: Concept C — Immersive Digital Twin

A full-viewport navy map sits beneath a compact floating header, two optional floating
sidebars, map tools and a compact timeline. Charcoal panels, muted cyan and the same
semantic symbols maintain continuity with the studio. Camera pitch and bearing work
without buildings or terrain services. Building footprints stay flat because height
data is unavailable; no synthetic extrusion is supplied.

Presentation mode hides editing controls and sidebars, expands the geographic view,
offers previous/next saved viewpoints, hotspot navigation, observation identity and
legend visibility, and restores the prior selection/camera/panel state on exit.
The persistent synthetic/research classification and concise limitations remain.
Browser full-screen is requested from the explicit Present or Full-screen action;
the layout remains usable if the browser declines.

## Semantic system

[DESIGN_TOKENS.json](DESIGN_TOKENS.json) defines both themes, surfaces, spacing,
typography, symbols, palettes and scientific states. The prototype CSS is a compact
implementation reference. Heat uses an ordered sand-to-rust scale, NDVI uses a distinct
vegetation ramp, and selection uses teal with a strong outline. Point glyphs distinguish
schools, medical facilities and transit. Roads use continuous lines; paths and temporary
geometry use distinct dashes. Null heat cells are transparent with explicit QA reasons.
Fixed thermal and optical domains do not change between comparison observations.

Labels and shape reinforce every scientific status. SYNTHETIC, PENDING,
NOT_PERFORMED and UNAVAILABLE never depend solely on color. Engineering gate
TH-012-E remains COMPLETED; TH-012-S remains BLOCKED; TH-012-V remains
NOT_PERFORMED. Prototype interactions confer no scientific acceptance.

## Inspector hierarchy

Every inspector begins with identity, geometry location and classification. Thermal
cells provide LST, QA, illustrative resolution and date. Hotspots add a thermal
profile, intersecting cells, support, vegetation context and nearby objects. Buildings
show footprint/use and explicitly unknown heights/occupancy. Roads and pedestrian
paths show category and measured length. Schools/hospitals/transit show facility
identity and unavailable capacities. Parks show footprint and unknown canopy.
Proposal/analysis inspectors show footprint, perimeter and local version context.
Source details and limitations precede planning actions; technical identifiers live in
an expandable **Expert Details** section. No raw JSON is the primary interface.

## Responsive behavior

| Width | Arrangement |
| --- | --- |
| 1920 | Expanded desktop panels, generous exposed map, full timeline |
| 1440 | Primary planning desktop, compact sidebars and map tools |
| 1280 | Narrower sidebars, reduced toolbar labels |
| 1024 | Panels start collapsed; open as temporary overlays |
| 390 | Map remains visible; layer/search/plan/inspector open as bottom sheets; compact timeline |

All controls are real buttons/inputs with accessible names, visible focus, an accessible
feature-list alternative and live selection announcements. The resizers accept arrow
keys; editable proposal handles accept arrow keys in 5 m increments. Dialogs trap
focus and close with Escape. Tooltips are supplementary to click and list inspection.
CSS supports reduced motion. Some dense labels and hit areas require production
accessibility refinement; WCAG conformance is not claimed.

## States and acceptance

Loading identifies local-map preparation. WebGL initialization failure leaves an
explicit error and a geographic list alternative. Searches have an empty state.
Unavailable layers expose specific prerequisite reasons. Satellite selection explains
the missing approved provider and preserves the active local style. QA masks remain
transparent. Local-storage failure preserves an in-memory draft and does not claim
a save. The gallery previews are labelled layout illustrations, not browser screenshots.

See [VERIFICATION.md](VERIFICATION.md) for actual checks and unresolved visual
acceptance. Concept B production implementation is owner-authorized; acceptance is recorded in
`../validation/TH-029-concept-b.md`. Original prototype-only claims remain historical.

## Global production page inventory

2026-12-11 owner request, ADR0044. The running `http://127.0.0.1:3001/?workspace=projects`
is the primary implementation reference. Inventory was limited to frontend routing,
query parameters, component entry points and authentication. No backend audit.

| Existing URL / entry | Current layout and shared components | Inconsistency and bounded change |
| --- | --- | --- |
| `/`, `/?workspace=projects`, signed out | React ProjectWorkspace; check-sso, sign-in button, StatusNotice | Old generic card; use Concept B authentication variant and shared AppHeader |
| Keycloak `/identity/realms/therma/protocol/openid-connect/auth` and `/login-actions/*` | Keycloak credential, validation, password visibility, expiry/info/logout forms | Default dark background/blue controls; inherited therma CSS theme, same local tokens/Inter |
| `/?workspace=projects`, signed in | Project/AOI connection disclosure; project selector/creation, boundary selection/editor and WorkspaceMap | Approved layout retained; global controls, notices, focus and neutral surfaces aligned |
| Selected project/AOI, Explore | Persistent StudyWorkspace, MapLibre, layer manager, inspector, timeline, toolbar | Approved Concept B retained; extract shared presentation only |
| Understand / six questions | Same map plus profiles, diagnosis, exposure and context | Retain analysis, tables/evidence/null reasons; inherit global component styling |
| Act | Same map plus recommendations, ScenarioCanvas, saved proposals/versions/comparison | Retain all interactions and immutable saves; inherit component styling |
| Impact | Same map plus priority and impact input workflows | Retain scientific limits, unavailable results and release gates |
| Data & Science | Same map plus DataStudio upload/acquisition/jobs, validation, provenance/reports | Retain actual APIs and embedded forms; align controls/tables/status surfaces |
| `/?demo=synthetic`, all five modes/six questions | Previously separate long landing/metrics/questions/schematic page | Use shared workspace shell/panels/toolbar/timeline styling; existing schematic and fixtures isolated |
| Panel layout; basemap administration | Existing disclosures inside layer manager; role-gated BasemapAdmin | Shared controls; no standalone settings/admin route exists |
| Synthetic EvidenceDialog; finding evidence; printable report | Native modal / analytical evidence sections / ResearchExports dialog | Shared tokens, backdrop, focus and spacing; no new confirmation flow |
| Loading, empty, partial, errors | StatusNotice, inline study/API/tile errors and retry controls | Same light surfaces, labelled severity and focus; keep actual error details |
| Access denied/session expiry | Project/API authorization errors and Keycloak login/info/expired forms | Shared notices/theme; no new route, permission or session policy |

There are no separate application account/settings/admin pages, project-card gallery,
search/filter page or creation/edit modal. Existing project/AOI creation is inline.
Keycloak's independently secured account/admin consoles retain upstream inheritance;
no new navigation to them is added. Authentication stays optional for the anonymous
demo and required for project data.

## Global production component contract

- `apps/web/public/design-tokens.css` implements the existing JSON light palette,
  typography assets, control/card/dialog radii and spacing. Both React and Keycloak
  load this one file from the canonical same origin. `styles.css` remains the global
  component foundation; `study.css` supplies the existing compact GIS layout.
- AppHeader supplies branding, context classification, existing destination link
  and existing account actions. Project management keeps its connection disclosure.
  The auth variant is a restrained centered form surface without map panels.
- WorkspaceLayout/useWorkspacePanels own modes, questions, rail, resizable desktop
  panels, tablet overlays, mobile sheets and Escape/focus return. Data access remains
  with the caller. REAL preference keys retain subject/project/AOI; anonymous demo
  layout uses `therma:synthetic:panels:v1`, fixture state its existing separate key.
- Existing MapToolbar, StudyPanelResize, StatusNotice, native evidence/print dialogs,
  controls and tables use shared tokens. Do not add a second design system/framework.
- The demonstration retains its established schematic, selectable areas, illustrative
  layer/legend domains, all six narratives, Simple/Expert and evidence modal. No
  geographic basemap, dated timeline, analysis or export is fabricated. Its empty
  acquisition ribbon uses the same timeline layout; persistent classification reads
  SYNTHETIC DEMONSTRATION, with NOT REAL OBSERVATIONS in the application header; the full demonstration classification remains visible in the mobile studio bar.
- Keycloak `therma` extends bundled templates and CSS; password visibility,
  validation, expiration, PKCE, redirects, sessions and authorization stay upstream.
  Only the theme mount/default is added to Compose; no realm/credential mutation.

### Global visual acceptance evidence

Completed. Actual before captures: `.artifacts/global-concept-b/before-complete/`.
Baseline command: `BASE_URL=http://127.0.0.1:3001 PLAYWRIGHT_CHROMIUM_EXECUTABLE=/Users/le.tri/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell npm --prefix apps/web run test:e2e -- global-design.spec.ts --workers=1 --output=../../.artifacts/global-concept-b/before-complete`.
Result: 6/6 PASS (55.4s), desktop1440/tablet1024/mobile390. Baseline contains default
entry, Keycloak login/validation, projects, five REAL modes, five demo modes/evidence.
Initial baseline selector assumed a nonexistent input-error id; the actual upstream
validation text was used in the passing capture. Original failed traces retained.


Production implementation checkpoints A–D passed: `npm --prefix apps/web run build`
(TypeScript/Vite), targeted Vitest28/28, `docker compose config --quiet`,
`docker compose up -d --build web` and `docker compose up -d --no-deps --wait identity`.
The existing configured build CA was reused; verification was never disabled.
Only web and identity containers were recreated, with all persistent volumes retained.

E normal-route acceptance: actual production default entry, login/password visibility/
validation, successful sign-in, project connection, Explore/Understand/Act/Impact/
Data & Science, native logout confirmation, logout and all synthetic modes/evidence
PASS at1440/1024/390. `after-responsive/` contains the passing6route cases. No unexpected
console/runtime/request/HTTP errors. The initial immediate computed-style check raced
CSS loading and was replaced by the browser's waiting CSS assertion; no theme defect.
The state test initially assumed outsider had no projects; retained integration
projects exist, so no account or data was changed to satisfy that assumption.

`states-isolation/`6/6PASS: actual missing-login-session form, held actual snapshot
loading, explicitly controlled403denial and recovery, authenticated outsider's actual
absence of access to the retained REAL project, explicitly controlled empty catalogue,
and REAL→anonymous demo→REAL identity/preference preservation at all 3 widths. During
the demonstration there were zero project API, tile or identity requests. REAL display
preferences and restored AOI were exact. Controlled denial/empty responses are UI test
states, not actual server evidence or fabricated scientific results. Natural elapsed
session timeout was not waited out; missing-session recovery and logout were exercised.

Preservation: `.artifacts/global-concept-b/preservation.json` proves both archive hashes,
realm import bytes, all roadmap statuses and scientific gates equal to the initial
snapshot. `python3 scripts/check_status.py`PASS; no eligible roadmap task resumed.
The runtime source is intentionally newer than the protected historical archives;
neither bundle was repackaged or overwritten.


Retained targeted shell/GIS regression:24/24PASS (5.1m), actual production at all
three widths, one worker, distinct `.artifacts/global-concept-b/regression/` traces
and captures. Exact command: `BASE_URL=http://127.0.0.1:3001 THERMA_REAL_GIS_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE=/Users/le.tri/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell npm --prefix apps/web run test:e2e -- workspace.spec.ts concept-b-workspace.spec.ts gis-temporal.spec.ts gis-layers.spec.ts gis-export-metadata.spec.ts --workers=1 --output=../../.artifacts/global-concept-b/regression`.
The filename filter also includes the existing connected `gis-workspace.spec.ts`.
Coverage includes retained canvas/camera/source/feature, six-question and five-mode
navigation, pointer/keyboard resize, desktop→mobile→desktop preferences, tablet
Escape/focus, real layer controls/identification/context/polygon/radius measurements,
actual-date playback, swipe/linked comparison, authorized geometry/evidence downloads
with exact lineage/units/legends, demo persistence/isolation, axe and reduced motion.
No cold/performance, backend audit, scientific processing or full TH-032 rerun.

Final global acceptance added the existing printable research modal to isolated
REAL restoration. Nine route/state cases passed; all three modal cases reproduced
missing focus return after Escape. The asynchronously disabled launcher had lost
focus before native showModal. ResearchExports now retains its launch-button ref,
closes the native dialog explicitly and returns focus on Escape or its close button.
No API/export content, proposal or dataset changes. Host build and frontend28/28
PASS after this focused correction; web-only rebuild and three affected browser
rechecks follow in `dialog-focus/`. Prior failing traces remain retained.


Final E result: all 36 distinct targeted production browser cases accepted:24 retained
GIS/workspace +9 global routes/states +3 REAL/demo/print focus cases after correction.
`dialog-focus.log`:3/3 PASS (59.9s) at1440/1024/390, including modal heading focus,
actual attributed image, Escape close and focus return. `frontend-dialog-focus.log`:
28/28 PASS; TypeScript/Vite and final web-only rebuild PASS. Services are healthy and
running at the numeric origin. The earlier9/12global run's three failures are the
reproduced focus defect; their traces are retained and superseded by the passing
three case recheck. No remaining failing acceptance case is being hidden.

Exact final commands (run from repository root):

```sh
npm --prefix apps/web run build
npm --prefix apps/web test -- src/App.test.tsx src/AppEntry.test.tsx src/ProjectWorkspace.test.tsx src/StudyContext.test.tsx src/mapPreferences.test.tsx src/api/client.test.tsx src/api/studyTransport.test.tsx src/ScenarioCanvas.test.tsx
docker compose config --quiet
docker compose up -d --build web
docker compose up -d --no-deps --wait identity
BASE_URL=http://127.0.0.1:3001 PLAYWRIGHT_CHROMIUM_EXECUTABLE=/Users/le.tri/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell npm --prefix apps/web run test:e2e -- global-design.spec.ts --workers=1 --output=../../.artifacts/global-concept-b/acceptance-final
BASE_URL=http://127.0.0.1:3001 PLAYWRIGHT_CHROMIUM_EXECUTABLE=/Users/le.tri/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell npm --prefix apps/web run test:e2e -- global-design.spec.ts --grep 'REAL study identity' --workers=1 --output=../../.artifacts/global-concept-b/dialog-focus
python3 scripts/check_status.py
```

Final summary and full changed-file inventory:
[acceptance-summary.json](../../.artifacts/global-concept-b/acceptance-summary.json),
[implementation-files.json](../../.artifacts/global-concept-b/implementation-files.json).
36 source/style/theme/test/documentation/assets files; no dependency, backend, schema,
source dataset, proposal version, private configuration or credential changes.
New shared components: AppHeader, WorkspaceLayout/useWorkspacePanels and MapToolbar.
Reused: StudyPanelResize, authorized WorkspaceMap/MapLibre, GisLayers/inspector/
timeline/analysis, StatusNotice and native evidence/export dialogs. Shared controls,
status surfaces and print-dialog focus were improved. Future pages reuse this system.

### Global screenshot index and visual review

45 original before PNGs and75 after PNGs are copied byte-for-byte into
`.artifacts/global-concept-b/screenshots/before/` and `screenshots/after/`.
The [complete index](../../.artifacts/global-concept-b/screenshot-index.json) records
original source paths and SHA256. All original captures and failed traces remain.
33 contact sheets in `visual-review/` were inspected, with full-size login, default
entry, REAL map, demo and mobile sheets inspected as well. Review found the approved
map hierarchy/identity retained, consistent light/teal auth and synthetic styling,
readable evidence/error states, dominant maps and no unintended page overflow or
control overlap. Panel content intentionally scrolls; questions/dates scroll sideways
inside their own controls. Desktop panels resize; tablet overlays/mobile sheets
retain the existing Concept B behavior. The desktop before project-management frame
caught Checking sign-in; tablet/mobile before frames show actual project controls.
After project-management frames show the loaded controls at all widths.

| Actual after capture | 1440 desktop | 1024 tablet | 390 mobile |
| --- | --- | --- | --- |
| Authentication | [Login](../../.artifacts/global-concept-b/screenshots/after/keycloak-login-desktop.png) | [Login](../../.artifacts/global-concept-b/screenshots/after/keycloak-login-tablet.png) | [Login](../../.artifacts/global-concept-b/screenshots/after/keycloak-login-mobile.png) |
| Project management | [Projects](../../.artifacts/global-concept-b/screenshots/after/project-management-desktop.png) | [Projects](../../.artifacts/global-concept-b/screenshots/after/project-management-tablet.png) | [Projects](../../.artifacts/global-concept-b/screenshots/after/project-management-mobile.png) |
| REAL workspace | [Explore](../../.artifacts/global-concept-b/screenshots/after/real-explore-desktop.png) | [Explore](../../.artifacts/global-concept-b/screenshots/after/real-explore-tablet.png) | [Explore](../../.artifacts/global-concept-b/screenshots/after/real-explore-mobile.png) |
| Synthetic workspace | [Demo](../../.artifacts/global-concept-b/screenshots/after/synthetic-explore-desktop.png) | [Demo](../../.artifacts/global-concept-b/screenshots/after/synthetic-explore-tablet.png) | [Demo](../../.artifacts/global-concept-b/screenshots/after/synthetic-explore-mobile.png) |
| Printable research dialog | [Report](../../.artifacts/global-concept-b/screenshots/after/printable-research-dialog-desktop.png) | [Report](../../.artifacts/global-concept-b/screenshots/after/printable-research-dialog-tablet.png) | [Report](../../.artifacts/global-concept-b/screenshots/after/printable-research-dialog-mobile.png) |

Other indexed captures cover entry, every existing analytical mode, synthetic
inspector/evidence, actual validation/missing-session/logout, controlled loading/
denial/empty states and restored REAL context. Additional actual GIS interaction
captures remain in `regression/` and its inspected contact sheets. No material
visual inconsistency remains in the verified routes. Administrator-only basemap
controls were not session-tested with an admin account; independently secured
upstream account/admin consoles have no THERMA navigation entry and retain default
inheritance. No natural elapsed timeout, new cold benchmark, licensed basemap setup,
scientific acceptance, commit, source packaging or external publication is claimed.
TH-012-E COMPLETED; TH-012-S BLOCKED; TH-012-V NOT_PERFORMED; comparability DRAFT.


Finalization recovery: implementation and all browser acceptance were already complete.
The interrupted last assertion found duplicate logout filenames in the screenshot
index. The canonical index now contains120unique original copies (45before,75after),
with every SHA256 equal to its source. Redundant/transient logout frames remain in
raw acceptance artifacts and `superseded-screenshots/`; the canonical logout samples
use the stable normal-flow captures. No builds, tests or service operations were
repeated on resume. Recovery record: [finalization-recovery.json](../../.artifacts/global-concept-b/finalization-recovery.json).
