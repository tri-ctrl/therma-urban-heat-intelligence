# Project workspace Concept B correction

Owner-directed frontend correction, 2026-12-11; ADR0045. The owner rejected the
current management page. Previous global visual acceptance is superseded for this
page; completed TH-029–032 and all scientific/release gates remain unchanged.

## Inspection and cause

Fresh actual Chrome inspected production `http://127.0.0.1:3001/?workspace=projects`,
the isolated synthetic demonstration, the accepted Keycloak login and Concept B
served through `http://127.0.0.1:8765/concept-b/index.html`. The prototype was not
opened through file://. Fresh before screenshots are retained in
`.artifacts/project-workspace-fix/before/`.

App routes to the expected ProjectWorkspace component. AppHeader, Inter and shared
light/teal tokens are loaded. The deployed asset names matched the retained build;
stale assets and missing tokens were not the cause. ProjectWorkspace still used
the legacy connection form. Its `project-connection[open]` rule imposed a 65dvh
scroll limit even when management was the entire page; at 390px the panel measured
548px high for 2077px of content. The generic two-column `workspace-grid` contained
only one populated column. Management had no project library or useful page-level
hierarchy, and creation/editor controls dominated the initial view.

The previous implementation extracted the shared shell and deliberately preserved
this management layout. Functional route/state checks and global tokens did not
establish visual compliance. The earlier desktop before screenshot also captured
the transitional Checking sign-in state. This correction uses settled actual
management screenshots, including the retained REAL project.

## Implementation

- `apps/web/src/ProjectWorkspace.tsx`: project navigation, clear page heading,
  actual authorized project cards with data mode/UTC creation date, bounded six-card
  display, loaded-project name search and REAL/SYNTHETIC filters, selected study
  panel/cards, creation/editor disclosures and explicit loading/empty/error states.
  Search/filtering does not change the selected project. Existing pagination,
  session scoping, role checks and API operations remain in place.
- `apps/web/src/study.css`: project-scoped Concept B layout and control styling;
  remove the drawer height limit for the full management page; use both desktop
  columns and a single document-scrolling mobile layout. GIS selectors retain
  their existing behavior.
- `apps/web/src/ProjectWorkspace.test.tsx`: loaded-library scope/isolation and
  explicit creation-mode regressions; adapt the geometry validation check to its
  disclosure.
- `apps/web/e2e/project-management.spec.ts`: focused actual production acceptance.

Reused unchanged: AppHeader, shared public/design-tokens.css and local fonts,
StatusNotice, native disclosures, WorkspaceMap, StudyWorkspace and its
WorkspaceLayout/useWorkspacePanels, MapToolbar, layer manager, inspector, timeline
and resize controls. No competing design system or component abstraction.
The synthetic demo has no directly related defect requiring a source change.
Accepted Keycloak theme and login assets are unchanged byte for byte.

## Verification checkpoint

TypeScript/Vite build and final Docker web-only build pass. Focused frontend tests
pass 17/17. The initial Docker attempt caught two unsupported Testing Library
`exact` type options in new tests; corrected before the successful deployed build.
The failed build log is retained; it never replaced the running service.

Production browser desktop3/tablet3/mobile3 pass sequentially with distinct output
directories. Covers settled project management, filters/search/pagination/refresh,
the retained REAL Al Reem project and original study, local form validation,
existing-boundary editor, five-mode navigation with the same mounted map/canvas,
map zoom interaction, return from the isolated demo and selected-AOI/preferences
retention. Normal flows have no runtime/console/HTTP/request errors and no API
writes. Controlled loading/403/empty cases are clearly labelled; these are UI
tests, not real access failures or scientific evidence. Login styling, password
visibility and successful actual authentication pass at all three widths.
Project page WCAG2/2.1/2.2 AA axe checks and horizontal-overflow checks pass.

The additional production CRUD check passes. It created the explicitly SYNTHETIC
project `a1354966-b487-470c-9e06-e2920ab7d7ba`, saved a new boundary, created its
immutable version 2, restored it after reload and archived it while retaining both
versions. Its scoped mutation log is in `isolated-crud-resumed/.../isolated-crud.json`.
Retained REAL project/study/proposal records were never edited. Ten distinct
production cases are accepted in total.

Two preliminary CRUD attempts failed on test-only `getByLabel(..., exact: true)`
selectors for wrapped select labels. The first made no writes; the second created
the one test project, then stopped at its selector. The passing run uses role-based
select locators and resumes that same project. No duplicate project or runtime
code change was required. Both failed traces/logs remain retained. Project creation
is evidenced by the successful production transition and the second retained
trace; the passing resumed case verifies the subsequent three scoped mutations.

The actual deployed main and lazy workspace JS/CSS hashes equal the tested host
build; main assets changed from index-DCyNgD0J.js/index-DunVeq3b.css to
index-Bo05Ee_B.js/index-BU1-z-5W.css. Lazy workspace JS changed from
ProjectWorkspace-BG7xlwzh.js to ProjectWorkspace-DphmDGfX.js. See
`.artifacts/project-workspace-fix/production-assets.json`.

Only web was rebuilt/recreated. All eight other container IDs are unchanged.
Protected shared tokens/login theme/realm, Compose, dependency lock, local private
configuration and both archive hashes match their captured originals; see
`.artifacts/project-workspace-fix/preservation.json`. No backend, algorithm,
dependency, migration, source-data, credential or volume changes, commit, source
packaging or publication. The production stack remains running.

## Commands

Run from the repository root. Logs are in `.artifacts/project-workspace-fix/`.

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/design/prototypes
node .artifacts/project-workspace-fix/inspect.cjs
npm --prefix apps/web run build
npm --prefix apps/web test -- src/ProjectWorkspace.test.tsx src/AppEntry.test.tsx src/App.test.tsx src/StudyContext.test.tsx
docker compose up -d --build web
BASE_URL=http://127.0.0.1:3001 PLAYWRIGHT_CHROMIUM_EXECUTABLE=/Users/le.tri/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell npm --prefix apps/web run test:e2e -- project-management.spec.ts --project=desktop --workers=1 --output=../../.artifacts/project-workspace-fix/desktop
BASE_URL=http://127.0.0.1:3001 PLAYWRIGHT_CHROMIUM_EXECUTABLE=/Users/le.tri/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell npm --prefix apps/web run test:e2e -- project-management.spec.ts --project=tablet --project=mobile --workers=1 --output=../../.artifacts/project-workspace-fix/responsive
BASE_URL=http://127.0.0.1:3001 PLAYWRIGHT_CHROMIUM_EXECUTABLE=/Users/le.tri/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell npm --prefix apps/web run test:e2e -- project-management.spec.ts --grep 'immutable boundary operations' --project=desktop --workers=1 --output=../../.artifacts/project-workspace-fix/isolated-crud
THERMA_UI_CRUD_RESUME_NAME='SYNTHETIC UI regression 1797016731111' BASE_URL=http://127.0.0.1:3001 PLAYWRIGHT_CHROMIUM_EXECUTABLE=/Users/le.tri/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell npm --prefix apps/web run test:e2e -- project-management.spec.ts --grep 'immutable boundary operations' --project=desktop --workers=1 --output=../../.artifacts/project-workspace-fix/isolated-crud-resumed
node .artifacts/project-workspace-fix/review.cjs
python3 scripts/check_status.py
git diff --check -- apps/web/src/ProjectWorkspace.tsx apps/web/src/ProjectWorkspace.test.tsx apps/web/src/study.css apps/web/e2e/project-management.spec.ts docs/adr/0045-project-workspace-concept-b-correction.md docs/TASK_STATUS.json SESSION_STATE.md docs/CONTINUATION.md
```

The first desktop and responsive runs preceded the additional isolated CRUD case;
their passing nine cases remain applicable to unchanged runtime source. No full
repository audit, TH-032 acceptance rerun, cold-load benchmark or science work.

## Visual evidence and limits

The 44 unique before/after canonical paths (6 before, 38 after) and original-byte
checksums are indexed in `.artifacts/project-workspace-fix/screenshot-index.json`.
Every canonical checksum equals its retained source. Seven contact sheets were
visually inspected, alongside full-size desktop/tablet/mobile project captures.
The full project page,
settled retained REAL selection, login and demonstration were inspected at desktop,
tablet and mobile widths; other retained state screenshots have contact sheets.
No initial management panel clipping, empty grid column or horizontal overflow
remains. Mobile uses vertical document scrolling; long existing fixture names are
preserved and wrap. Loaded-project search is explicitly local to fetched pages.
The demonstration remains schematic. Existing licensed-basemap and scientific
limitations are unchanged. No unrelated page redesign was undertaken.

| Actual project page | Before | After, same initial project | After, retained REAL project |
| --- | --- | --- | --- |
| 1440px | [Before](../../.artifacts/project-workspace-fix/screenshots/before/projects-1440.png) | [After](../../.artifacts/project-workspace-fix/screenshots/after/projects-default-desktop.png) | [REAL](../../.artifacts/project-workspace-fix/screenshots/after/projects-real-study-desktop.png) |
| 1024px | [Before](../../.artifacts/project-workspace-fix/screenshots/before/projects-1024.png) | [After](../../.artifacts/project-workspace-fix/screenshots/after/projects-default-tablet.png) | [REAL](../../.artifacts/project-workspace-fix/screenshots/after/projects-real-study-tablet.png) |
| 390px | [Before](../../.artifacts/project-workspace-fix/screenshots/before/projects-390.png) | [After](../../.artifacts/project-workspace-fix/screenshots/after/projects-default-mobile.png) | [REAL](../../.artifacts/project-workspace-fix/screenshots/after/projects-real-study-mobile.png) |

Final state: complete. All nine services are running and healthy; only web changed
container identity. The 16 captured protected files match their originals. No
further frontend build or browser run is needed for unchanged source. Exact next
action: stop after this targeted correction; no scientific continuation.
