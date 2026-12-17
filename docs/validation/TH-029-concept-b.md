# Concept B recovery and workspace acceptance

## M0 — completed

Authority: `docs/design/prototypes/concept-b/index.html`, shared CSS/JS,
`docs/design/DESIGN_TOKENS.json` light tokens. A/C are not selected; assets preserved.
TH-029–031 accepted engineering is retained; TH-032 remains in_progress.
Recovered `browser-acceptance.log`: 21/21 passed across three widths. Later
`browser-final-gis.log` ends after eight passing desktop/tablet cases without a final
summary; do not infer mobile/final acceptance. Completed additive display jobs/V11,
clean install and unit/API evidence remain retained. No completed task is repeated.
All GIS requirement/specification/design files are present. Relevant `.agents/skills`
are absent in the checkout and checked ancestors; no missing GIS requirement found.

Prototype browser smoke passes in current native Chrome; earlier browser block is
historical. Screenshot: `docs/design/prototypes/screenshots/2026-12-07T06-56-12-081Z/planning-default.png`.
The prototype's readiness flag precedes map paint; a settled capture remains pending.
Original source, configuration, migration, volume and protected archive fingerprints
captured in `.artifacts/TH-029/concept-b/preservation-before.json`; staged/unstaged
patches and status saved alongside it. No data acquisition/processing.

## M1 — completed (2026-12-07)

Translate light tokens, compact shell, dominant map, direct pointer/keyboard panel
resizing, tablet overlays/mobile sheets. Reuse existing context, MapLibre, navigation,
scientific panels, real APIs and display preferences. Keep exact source/feature/camera.
Target build, relevant frontend tests and sequential real-study browser workflows at
1440/1024/390; inspect prototype/production screenshots and record actual results.
No M2–M10 implementation or final bundle in this execution.

## M1 implementation and intermediate checks

Existing components now use Concept B's neutral/teal light tokens and compact shell,
panel rail, fixed viewport, desktop pointer/keyboard separators, tablet overlays and
mobile bottom sheets. One MapLibre/context remains mounted. Narrow panels default
closed, are mutually exclusive, close with Escape/focus return, and do not overwrite
desktop open/closed preferences. Observation/source configuration is disclosed;
actual layer rows remain prominent. Scientific fields, fixed domains and APIs unchanged.

Recovery desktop browser PASS1/1 (11.1s). Native prototype smoke and settled captures
PASS at1440/1024/390, no page errors (prototype renderer remains visually blank in these
captures; shell/tokens inspected, no new prototype implementation claim). Initial
frontend run8passed/1failed because JSDOM lacks matchMedia; added explicit desktop mock
to existing ProjectWorkspace test. Retry9/9 PASS. Initial M1 browser2passed/1failed:
mobile timeline previous target17.5x28px; minimum width corrected to28px. Final full
responsive retry and screenshot review pending. Logs retained, no failed run overwritten.

## Final M1 acceptance

PASS. No remaining M1 criterion is unverified. Actual production at
`http://127.0.0.1:3001/` was compared with the approved prototype shell, shared CSS
and light tokens. Desktop panels are284/326px by default; the map is the largest
region. Browser assertions verify map width and height each exceed50%of the viewport
on initial1440/1024/390 layouts and that the timeline fits the viewport. Screenshots
were visually inspected for proportions, type/spacing, layers, selected feature,
source/null state, overlays/sheets and overflow. Scientific thermal20–65°C domain is
retained instead of adopting the prototype's illustrative30–48°C domain.

The reference prototype opened and captured its actual shell without page errors,
but geographic fixture rendering remained blank even using native Chrome/defaultGL.
No prototype source was changed to address this. Production screenshots show actual
retained geographic observations and selection. Full prototype interaction acceptance
is not claimed; this does not block translating the approved shell or M1 production
verification.

Exact commands from repository root (each browser invocation sequential):

| Command | Actual result / artifact |
| --- | --- |
| `python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/design/prototypes` | Local reference opened with Chrome |
| `node docs/design/prototypes/verify.cjs --smoke` | PASS; prototype-smoke.log; actual PNG/trace under docs/design/prototypes/screenshots/2026-12-07T06-56-12-081Z |
| `node .artifacts/TH-029/concept-b/capture-prototype.cjs` | PASS3widths/no page errors; prototype-native.log and prototype-*.png; renderer limitation above |
| `BASE_URL=http://127.0.0.1:3001 THERMA_REAL_GIS_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' npm --prefix apps/web run test:e2e -- gis-workspace.spec.ts --project=desktop --workers=1 --output=../../.artifacts/TH-029/concept-b/playwright-recovery` | Recovery PASS1/1(11.1s); browser-recovery.log |
| `npm --prefix apps/web run build` | PASS TypeScript/Vite; build-final.log. Existing large-chunk warning retained; no performance guarantee |
| `npm --prefix apps/web test -- --maxWorkers=4 StudyContext.test.tsx mapPreferences.test.tsx GisPanels.test.tsx ProjectWorkspace.test.tsx` | Final PASS9/9(9.08s); frontend-preferences.log |
| `docker compose build web` | PASS; latest web-image-preferences.log includes TypeScript/Vite build |
| `docker compose up -d --no-deps --wait web` | PASS; latest web-start-preferences.log; only web replaced |
| `BASE_URL=http://127.0.0.1:3001 THERMA_REAL_GIS_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' npm --prefix apps/web run test:e2e -- concept-b-workspace.spec.ts gis-workspace.spec.ts --workers=1 --output=../../.artifacts/TH-029/concept-b/playwright-final` | PASS6/6(1.4min), all3widths; browser-final.log |
| `BASE_URL=http://127.0.0.1:3001 THERMA_REAL_GIS_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' npm --prefix apps/web run test:e2e -- concept-b-workspace.spec.ts --workers=1 --trace=on --output=../../.artifacts/TH-029/concept-b/playwright-visual-final` | PASS3/3(53.5s); browser-visual-final.log; settled layer screenshots and traces |
| `BASE_URL=http://127.0.0.1:3001 THERMA_REAL_GIS_UI=1 PLAYWRIGHT_CHROMIUM_EXECUTABLE='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' npm --prefix apps/web run test:e2e -- concept-b-workspace.spec.ts --project=desktop --workers=1 --trace=on --output=../../.artifacts/TH-029/concept-b/playwright-preference-transition` | PASS1/1(20.6s); browser-preference-transition.log; final media-transition preference fix verified |
| `python3 -m unittest discover -s tests -p test_state.py -v` | PASS6/6; state-tests.log |
| `python3 -O scripts/check_status.py` | PASS; completed30, in_progress1(TH032), blocked1(TH012); ready none |
| `python3 scripts/gis_preservation.py .artifacts/TH-029/concept-b/preservation-before.json` and same command with preservation-final.json | Exact JSON equality PASS; source/cells/components/objects/approvals/manifests/migrations/private config/volumes and protected archive unchanged;0activejobs |
| `git diff --check` | PASS |

Browser checks include actual pan gestures, authoritative hotspot selection and
profile/null reasons, all six questions and five research modes without map remount,
exact source/camera/feature retention, pointer and keyboard panel resize, narrow-panel
focus/Escape, viewport transitions restoring current desktop preferences, same-origin
source loading, missing thermal selection, profile503/retry and axe WCAG2/2.1/2.2AA
tag checks. This is targeted acceptance, not a full WCAG conformance claim.

M0/M1 changed-file inventory is `.artifacts/TH-029/concept-b/changed-files.json`.
Production files: StudyWorkspace.tsx, new StudyPanelResize.tsx, study.css,
ProjectWorkspace.tsx and its existing test; new concept-b-workspace.spec.ts,
gis-workspace.spec.ts and helpers/study.ts. Documentation: AGENTS.md, README.md,
UIUX_DESIGN.md, design authority/spec/integration/comparison/verification/screenshot
index, ADR0041, task evidence, roadmap/task/session/continuation. Prototype source,
tokens, other prototypes, backend/contracts/science/configuration are preserved.
No dependencies, migrations, source processing, commits or external publication.

Original archive SHA256 remains
bca183b86c43a97a85cf5a3c89a5f1c609c79fb7a560e9e5f93cf3228c1d50c3.
TH-012-E COMPLETED; parent/S BLOCKED; V NOT_PERFORMED; policy DRAFT. No3.0bundle
prepared. TH032 remains in_progress with final integrated/cold/export/packaging
acceptance pending. Legacy layer/temporal/intervention browser flows need the new
panel-navigation helpers before their later acceptance; no failures are inferred
from suites not run. Stop after M1 as requested.

Exact next action: reconcile M2 against completed TH-030 evidence and current lazy
panel mounting; carry forward verified cancellation/deduplication/snapshot results
without repeating completed engineering. Skip verified checkpoints, select the next
incomplete one, and adapt its legacy browser navigation when reached. Final isolated
cold/GIS regression and versioned3.0packaging remain M10, not this execution.
