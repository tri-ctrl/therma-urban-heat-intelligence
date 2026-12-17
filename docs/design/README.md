# THERMA 3.0 — isolated design package

**Concept B approved by the owner · production authority as of 2026-12-07.**

The exact reference is `docs/design/prototypes/concept-b/index.html`, its shared
CSS/JavaScript and `DESIGN_TOKENS.json` light theme. Concept A and Concept C are not
selected. Production uses one existing React/MapLibre workspace; future frontend
changes follow Concept B. Prototype data must never enter production. Concept C and
the gallery remain archived references; do not add production concept switching.

The archived design study contains two layouts sharing one MapLibre map foundation. Planning Studio is a professional light
planning desk. Immersive Digital Twin is a dark geographic workspace with floating
panels and presentation mode. The archived prototypes can switch modes without losing
camera, features, layers, dates or proposal geometry. Concept A is not included.

## Preview

From the repository root:

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/design/prototypes
```

Open **http://127.0.0.1:8765/** for the gallery, **/concept-b/** for Planning Studio,
or **/concept-c/** for Digital Twin. Use a WebGL-capable browser. No build, install,
account, external fonts, tiles or backend services are needed. MapLibre 5.15.0 and
Inter font assets were copied from the already installed frontend dependencies;
their licences are in `prototypes/vendor/`. Serve over HTTP; direct file opening
does not reliably support ES modules or local browser storage.

## Start here

1. Select **Canal district** in the overview, or click its map geometry. Inspect
   overlapping features, source details, LST/NDVI profile and context buffers.
2. Change observation dates, layer opacity and basemap; try swipe, linked side-by-side
   and opacity comparison. Satellite has an explicit unavailable state.
3. Open **Plan**, draw a footprint and finish with Enter or Finish. Edit vertices,
   save a local version, reopen and compare footprints. Switch to Digital Twin to
   view the same proposal. Saved proposals persist only in this browser.
4. Try **Present** in Digital Twin. Viewpoints, hotspots and legend visibility remain
   available while synthetic classification and scientific limitations stay visible.

Desktop sidebars collapse and resize; at 1024 px they start collapsed; at 390 px they
open as bottom sheets. Search and the feature table offer a map-selection alternative.

## Files

| File | Purpose |
| --- | --- |
| [UI_UX_SPECIFICATION.md](UI_UX_SPECIFICATION.md) | Shared UX, layouts, responsive behavior and states |
| [DESIGN_TOKENS.json](DESIGN_TOKENS.json) | Semantic light/dark tokens, ramps, symbols and statuses |
| [MAP_INTERACTION_SPEC.md](MAP_INTERACTION_SPEC.md) | Working interactions and geographic limits |
| [CONCEPT_COMPARISON.md](CONCEPT_COMPARISON.md) | Mode comparison and recommendation |
| [INTEGRATION_PLAN.md](INTEGRATION_PLAN.md) | Existing React/MapLibre reuse, contracts, gaps and sequence |
| [VERIFICATION.md](VERIFICATION.md) | Exact executed checks, blocked browser acceptance and preservation evidence |
| [prototypes/index.html](prototypes/index.html) | Interactive prototype gallery |
| [prototypes/concept-b/index.html](prototypes/concept-b/index.html) | Planning Studio entry |
| [prototypes/concept-c/index.html](prototypes/concept-c/index.html) | Digital Twin entry |
| `prototypes/shared/` | One renderer, stylesheet, layer registry, fixtures and spatial helpers |
| `prototypes/screenshots/` | Reserved for actual browser screenshots and sequential traces |

## Scientific and production boundaries

**PROTOTYPE DATA — NOT SCIENTIFIC RESULTS.** Geometry and all values are invented,
deterministic illustrations. They are not actual Al Reem observations. Classification
is SYNTHETIC; review is PENDING; validation is NOT_PERFORMED. Existing gates remain
TH-012-E COMPLETED, TH-012-S BLOCKED, TH-012-V NOT_PERFORMED. Population, building
heights/shadows and intervention impact remain unavailable. LST is not air temperature
or UTCI. Proximity does not establish causation, occupancy or heat exposure.

The original design-only write boundary is superseded by the owner's production
implementation instruction. See [ADR 0041](../adr/0041-concept-b-production-authority.md)
and [continuation](../CONTINUATION.md). Preserve prototype source and invented fixtures
as design assets; production retains authorized data, services and scientific gates.

Known prototype limits: local planar geometry estimates, convex approximate context
buffers, flat buildings, small fixture inventory, compact typography, no general
topology editing, no real authentication/data/search services and no scientific claims.
Browser/visual acceptance has not passed unless explicitly recorded in VERIFICATION.md.
