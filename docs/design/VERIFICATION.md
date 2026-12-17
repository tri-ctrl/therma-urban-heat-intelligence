# Prototype verification — actual evidence

This report separates executed logic checks from browser/visual acceptance. No
browser screenshot is fabricated or substituted with the gallery's layout illustrations.

## Executed checks

Commands run from the repository root:

| Exact command | Result |
| --- | --- |
| `node --check docs/design/prototypes/shared/workspace.js` | PASS · JavaScript parses |
| `node --check docs/design/prototypes/verify.cjs` | PASS · browser suite parses |
| `node docs/design/prototypes/logic-check.cjs` | PASS · 12 DOM/state/geometry/style checks |
| `git diff --check` | PASS · existing tracked diff has no whitespace errors |
| Python JSON load of `docs/design/DESIGN_TOKENS.json` | PASS · valid JSON |

The logic suite uses the installed JSDOM with an explicit map double. It checks all
available registry layers mount, fixture IDs/classification/nulls, closed finite geometry,
known metric distance/area, expanded-buffer context, inspector variants, mode-state
preservation, date/opacity source changes, immutable local proposal versions, unavailable
analyses and the complete generated style with the installed MapLibre style-spec
validator. Its machine-readable result is
[LOGIC_VERIFICATION.json](prototypes/LOGIC_VERIFICATION.json).

These results do **not** prove browser layout, WebGL rendering, gestures, performance,
full-screen permission, actual focus behavior or screenshot quality.

## Historical browser execution block (design-only session)

The environment has the existing Playwright package and native Google Chrome.
`node docs/design/prototypes/verify.cjs --smoke` was attempted. Chrome failed inside
the sandbox with SIGABRT/EPERM before page navigation. Native escalation requests
for the browser command, with and without a prefix rule, returned
`Rejected("approval request failed")`. Browser access was unresolved in that earlier session. The 2026-12-07 run below supersedes this limitation.

The static preview server was started with the existing approved command prefix:

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/design/prototypes
```

A sandboxed `curl -I http://127.0.0.1:8765/concept-b/` could not connect; an escalation
request for that read-only check also returned `approval request failed`. A successful
HTTP response or browser preview is therefore not claimed. The owned preview process
is stopped at handoff; use the command above to start your local preview.

Once browser launch is permitted, run the preview server and then, sequentially:

```sh
node docs/design/prototypes/verify.cjs
```

`PROTOTYPE_URL` can select another local server URL. The suite uses installed Chrome
by default; `PLAYWRIGHT_CHROMIUM_EXECUTABLE` can specify another installed Chromium.
No browser or dependency installation is performed. Browser tests use a fresh isolated
context and synthetic local proposals, not production data. The suite writes a unique
run directory under `prototypes/screenshots/` and never shares a trace output directory
with production suites. Until it passes, its authored assertions are not evidence.

## Visual acceptance still required

All items below are **NOT_CAPTURED / NOT_VISUALLY_REVIEWED**:

- Planning Studio default, hotspot inspector, layer manager and intervention canvas.
- Digital Twin default, hotspot visualization and presentation mode.
- Observation timeline, swipe/side-by-side comparison and spatial context buffers.
- 1920/1440/1280/1024 desktop/tablet layouts and 390 px mobile layouts/bottom sheets.

Use actual screenshots to inspect map size, panel proportions, typography, contrast,
alignment, clipping, map readability and interaction consistency. Full browser and
accessibility acceptance remain incomplete; no WCAG or performance claim is made.
Pointer drag editing, drag/drop layers, gestures and full-screen require particular
attention because a DOM double cannot verify them.

## Production protection

Before edits, SHA-256 fingerprints were recorded for **472 existing non-design files**,
including staged and unstaged production work. A later full comparison found **zero
changed or removed existing files**. Staged/unstaged Git diff fingerprints were also
preserved. All newly created deliverables are under `docs/design/`. No task/session
state, migrations, databases, Docker files, algorithms, configuration or datasets were
modified. The existing `prototype/index.html` and design references remain untouched.
No commit, publication, acquisition or scientific execution was performed.

The protected THERMA 2.0 archive is not opened for modification or repackaged. The
existing scientific gates are unchanged: TH-012-E COMPLETED; TH-012-S BLOCKED;
TH-012-V NOT_PERFORMED. Production integration waits for explicit owner approval.

## 2026-12-07 Concept B production recovery

Native Chrome now opens Concept B at `http://127.0.0.1:8765/concept-b/`.
`node docs/design/prototypes/verify.cjs --smoke` PASS; actual screenshot/trace in
`prototypes/screenshots/2026-12-07T06-56-12-081Z/`. Reference captures at1440/1024/390
are in `.artifacts/TH-029/concept-b/prototype-*.png`; the full prototype interaction
suite was not rerun. No prototype HTML/CSS/JS, fixture or token asset was changed.
Concept B is approved; A/C are not selected. Production acceptance is separate:
see `../validation/TH-029-concept-b.md` for actual real-study browser/visual evidence.
