# Approved Concept B React / MapLibre integration

Concept B is owner-approved (2026-12-07). Concept A and C are not selected.
Use `prototypes/concept-b/index.html` and the light tokens as the production authority.
The original TH-029–032 acceptance remains; M0–M10 are execution checkpoints only.
Never import prototype fixture data or planar scientific calculations into production.

## Reuse the existing foundation

| Existing frontend | Intended reuse |
| --- | --- |
| `apps/web/src/main.tsx`, `App.tsx`, `ProjectWorkspace.tsx` | Entry, authenticated real/synthetic project boundaries and authorized study selection |
| `StudyWorkspace.tsx`, `StudyContext.tsx` | Mounted workspace, common selection, project/AOI/publication identity, cached study analysis and proposal canvas |
| `WorkspaceMap.tsx`, `useGisMap.ts` | MapLibre lifecycle, scoped layer sources, feature identification and geographic selection overlays |
| `gis.ts`, `mapPreferences.ts` | Layer registry/order, camera and scoped display preferences |
| `GisPanels.tsx` | Existing layer controls, basemap configuration, exact feature inspector and accessible feature table |
| `GisTimeline.tsx`, `GisComparison.tsx` | Publication-date inventory, separate observations, temporary linked comparison maps |
| `GisQueryTools.tsx`, `ScenarioCanvas.tsx`, `ProposalCatalogue.tsx` | Existing bounded drawings/measurements and versioned proposal geometry |
| `StudyAnalysis.tsx`, `HeatProfile.tsx`, `SpatialContext.tsx` | Linked research summaries and limitations |
| `ResearchExports.tsx`, `EvidenceDialog.tsx` | Existing authorized research export and provenance surfaces |
| `api/studyTransport.ts`, `api/client.ts`, generated types | Bounded in-flight GET sharing, authentication and canonical contracts |
| `styles.css`, `study.css`, installed Inter/MapLibre | Start from existing local fonts/dependencies and scoped styling |

## Shared component structure

```text
Authenticated Project / StudyProvider (existing)
  ConnectedStudy (existing; Concept B only)
    Compact research navigation + scientific status
    PersistentMapCanvas (existing exact sources and identity)
    LayerManager + accessible feature table
    ContextInspector + source evidence
    ObservationTimeline + existing comparison controller
    Existing proposal canvas, catalogue and authorized research exports
```

Apply the light semantic tokens to the existing shell; no alternate theme/workspace
provider is needed. Preserve the mounted map, exact selections and approved scoped
preferences. Desktop panels resize by pointer/keyboard; tablet overlays and mobile
bottom sheets leave the map visible. No tokens or signed URLs enter preferences.

## Canonical API reuse

Read from `packages/contracts/openapi.json`, using its existing generated frontend
types rather than a parallel API:

- `GET /study/snapshot` and `/study/analysis` for selected-study inventories/context.
- `/gis/basemaps` for project-approved local/remote basemap configurations.
- `/gis/features`, `/gis/context-geometry`, `/gis/statistics`, `/gis/query`,
  `/gis/extent` and scoped `/gis/tiles/{kind}/{z}/{x}/{y}` for exact, bounded geography.
- `/hotspots`, `/hotspots/cells`, `/hotspots/layers`, `/spatial-context` and
  `/urban-objects` for existing research geometry and mapped context.
- `/scenarios`, `/scenarios/{id}` and
  `/scenarios/{id}/versions/{other}/comparison` for immutable proposal versions.
- `/gis/exports` for restricted, authorized research outputs.

Names here are paths relative to the existing `/api/v1` prefix. Respect methods,
parameters and authorization in the actual OpenAPI contract. No new API is required
merely to rearrange the workspace.

## Remaining integration limits

Layer and feature metadata must be sufficient for the new concise inspector variants,
including explicit units, QA, native resolution, source dates and unavailable reasons.
Add fields only after checking the current response types. Geographic search may need
a bounded authorized name index or configured geocoder; external services require an
approved provider/licence. Saved viewpoints may require a scoped preference extension.
Building extrusion requires an actual approved height field with units and lineage;
none is assumed. Production geometry validation and backend context replace local
convex buffers. Shadow, population and calibrated intervention impact remain outside
this layout change and behind their existing missing-evidence gates.

## Recommended sequence and regressions

1. M0: reconcile interrupted evidence and persist Concept B authority (completed).
2. M1: translate the approved shell/tokens/panels into existing components, retaining
   shared study/camera/selection and connected research navigation. Run targeted
   real-study responsive/keyboard/browser checks and inspect screenshots; stop.
3. Later runs reconcile M2–M9 against existing accepted implementations, then M10
   handles final regression, preservation and the separate 3.0 bundle. Do not repeat
   completed display preparations or scientific processing.

Key risks: map resize/padding shifts on mode changes, duplicate canvases/listeners,
stale response/selection races, lost unsaved geometry,
incorrect layer stacking, cross-project preference leaks, map gesture conflicts,
limited WebGL resources during comparison and mobile panel/viewport clipping.
Engineering completion never changes scientific review or release permissions.
