# THERMA 3.0 GIS requirements

Owner-authorized 2026-12-06. Research product engineering extends the completed
2.0 local baseline; TASK_STATUS.json remains the only task tracker. TH-012-E is
COMPLETED, S/parent BLOCKED, V NOT_PERFORMED; comparability policy remains DRAFT.

## Functional requirements and acceptance ownership

| Requirement | User behavior and exact acceptance | Task |
|---|---|---|
| Study identity | One context contains member/project, immutable AOI version, thermal display/source run, independent optical run, hotspot run/component, catalogue and proposal version. Each request uses these exact references. Explicit unavailable/stale choices show a reason and cannot select another source silently. | TH-029 |
| Map workspace | Compact modes Explore, Understand, Act, Impact, Data & Science; full-height map, collapsible/resizable layer/inspector panels, toolbar, timeline and fullscreen. Mode changes retain camera, AOI, feature and observations. Six research questions open implemented panels. | TH-029 |
| Reliable hydration | Authorized bounded snapshot; lazy analytical mounting, obsolete-request abort, identical-read deduplication, bounded concurrency, shared profile/context. Measure full authenticated readiness separately from sign-in shell in repeated cold three-session tests. | TH-030 |
| Basemaps | Administrator-managed validated configured sources only: compatible style, raster XYZ, vector, WMS/WMTS/local. Light/dark offline fallback, attribution, external failure recovery. No fabricated street/imagery option, downloads or redistribution. | TH-031 |
| Catalogue | Group/search layers; toggle, opacity, ordering, zoom, legend, dates, scientific class/status, source metadata, availability/missing reasons, render scales. Existing COGs for rasters and scoped MVT for large vector catalogues. | TH-031 |
| Identify/link | Click overlapping published features; exact backend cell/component/object/proposal values with units/QA/dates/lineage. Map/list/table selection and zoom share stable IDs. Hover highlights locally without requests. Technical details expand in Expert. | TH-031 |
| Context | Published components/cells, existing direct/100/300/500m context and requested versus AOI-clipped geometry. Current objects and historical thermal association never imply causation. | TH-031 |
| Time/compare | Actual source timestamps/IDs; independent optical/thermal dates. Approved window, candidate inventory, acquisitions, publications and accepted observations distinct. Step/play only available dates; show gaps. Swipe and synchronized maps preserve common temperature domain/units and comparability warnings. No analytical difference. | TH-031 |
| Query/measure | Coordinate jump, object/category search, bounded temporary polygon/radius query, distance/area, zoom/clear. PostGIS metric/geography calculations; accessible coordinates/table. Temporary geometry cannot mutate approved AOI. | TH-031 |
| Dashboard | Exact selected-source observation/coverage/valid-cell/object/component counts, readiness, missing inputs and descriptive charts only from real supported values. No invented trends or zero-filled unknowns. | TH-031 |
| Intervention | Shared map canvas using existing candidate/scenario services; edit/draw, baseline/overlap, immutable version save, catalogue reopen, version compare, assumptions/missing inputs. Footprint is not shadow or benefit. | TH-032 |
| Persistence | Non-sensitive camera, configured basemap, layer settings/order, panel sizes, source references scoped by member/project/AOI. No token persistence. Validate restored state and explicit stale references. | TH-032 |
| Export | Authorized research evidence JSON, permitted selected geometry, attributed map snapshot and print view with exact dates/units/legends/classification. Server release policy cannot be overridden by client labels. | TH-032 |

## Non-functional requirements

- Security: JWT verification and project membership on every read/tile/export; no
  bearer tokens in URLs or browser persistence. Private originals and signed URLs
  never appear in map preferences, logs or registry configurations. Source URLs are
  administrator controlled, bounded and allowlisted. No server-side arbitrary fetch.
- Scientific: LST/air/UTCI distinct, OBSERVED/ASSOCIATED/MODELLED/SYNTHETIC evidence
  separate from review. Null with reason. Native resolution/QA/time/hash preserved.
  WorldCover explicitly **2021 historical context**. No inference of 2024–2026
  observations from the approved summer window. Current objects do not establish
  historical occupancy or cause. No unapproved difference, cooling or impact.
- Performance: retain four DB connections and current timeouts until measured.
  Bounded read queues and tile sizes; no whole urban catalogue downloads. Targets
  remain local sample targets, never production capacity guarantees. Report cold,
  warm, shell and authenticated hydration separately with exact environment.
- Usability: 1440/1024/390px, no horizontal overflow/clipped controls, visible focus,
  keyboard coordinate/table alternatives, loading/error/retry/empty/partial states,
  simple summaries and expandable technical evidence. Inspect actual screenshots.
- Preservation: additive migrations only, unchanged originals/runs/approvals/source
  hashes/migration checksums/credentials/volumes; no reingestion or volume deletion.
  Protect 2.0 archive SHA256 bca183b86c43a97a85cf5a3c89a5f1c609c79fb7a560e9e5f93cf3228c1d50c3.

## Delivery gates

TH-029–TH-032 acceptance strings are mandatory. Checkpoints record actual commands,
results, screenshots and failures. A task stays in_progress until all criteria pass;
missing external inputs are recorded specifically. A separate versioned 3.0 source
bundle is created only after all applicable GIS checks pass, without external
publication. Never claim planned capabilities as implemented.
