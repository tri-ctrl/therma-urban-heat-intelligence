# Map interaction contract

Concept B is owner-approved for the existing production React/MapLibre workspace
(2026-12-07); A/C are not selected. This prototype behavior inventory is a visual
reference, not new scientific/API acceptance. All prototype fixtures and values are
SYNTHETIC and must never enter production. Authoritative production requirements
remain `../product/THERMA_3_GIS_REQUIREMENTS.md` and TH-029–032. No production
concept switch, Digital Twin or presentation workspace is authorized.

| Action | Working prototype behavior |
| --- | --- |
| Pan / zoom | MapLibre drag, wheel, keyboard navigation and visible +/− controls |
| Bearing / pitch | Native gestures and explicit sliders; reset sets both to zero |
| Fit study | Returns to the illustrative district bounds |
| Hover | Concise feature name, type, synthetic status and thermal value where relevant |
| Click / overlaps | Rendered feature identification, bounded overlap chooser, selected geometry outline and inspector |
| Feature list | Search/filter rows select the same feature and highlight its map geometry |
| Geographic search | Local name search; category filtering applies to mapped urban objects |
| Coordinate navigation | Validates WGS84 latitude/longitude and moves the camera |
| Zoom / clear | Inspector actions fit the actual geometry or clear selection and context |
| Context menu | Centre map, start radius, start proposal or copy the selected location |
| Polygon drawing | Click ≥3 vertices, Enter/Finish to complete, Backspace/Undo and Escape/Cancel |
| Radius selection | Centre and edge clicks define a 64-segment metric circle |
| Distance | ≥2 clicked points; metres computed in the local metric frame |
| Area | ≥3 points; area/perimeter in metres, m² or hectares |
| Proposal edit | Draggable handles and arrow-key handle movement; apply explicitly |
| Save / reopen | Browser-local immutable geometry versions; reopen exact saved geometry |
| Version comparison | Same map shows saved footprint as gold dashes; textual footprint metrics |
| Context radius | Direct intersection or 100/300/500 m; geometry, counts and linked objects recomputed |
| Timeline | Discrete available dates, previous/next and finite playback; no interpolated gaps |
| Vegetation selection | Independent date selector; NDVI source and inspector context update |
| Chart selection | A profile point selects the corresponding thermal observation and map layer |
| Swipe | Full-size synchronized second map clipped by an accessible divider slider |
| Side by side | Two maps, independent thermal sources and bidirectional linked camera |
| Opacity comparison | Second map blended above the same extent with an opacity slider |
| Layers | Group/search/toggle/opacity, expandable legend/metadata, zoom-to and within-group ordering |
| Layer ordering | Pointer drag/drop plus named Move up/down buttons usable by keyboard |
| Basemaps | Light, dark and street are local illustrative styles; switching preserves overlays and state |
| Satellite | Explicit unavailable dialog; no unauthorized external requests |
| Full screen | Explicit browser full-screen request with permission failure feedback |
| Workspace mode | CSS layout/theme switch; existing canvas and shared state survive |
| Presentation | Hide editing, navigate viewpoints/hotspots, toggle legend and restore previous workspace |

## Linked context

Selecting a hotspot highlights its fixture polygon and intersecting analytical cells.
The inspector computes illustrative LST and independently selected NDVI summaries.
Changing the buffer recomputes proximity against the actual small fixture collection.
Counts are geometry intersections, not occupancy, personal exposure or causes of heat.
Context category buttons open the linked object table and filter map infrastructure.
Selected proposal geometry is the same object in either workspace mode.

## Units, geometry and limits

All geometry is GeoJSON in EPSG:4326. Local metric conversion uses the fixture origin,
101,200 m/longitude-degree and 111,320 m/latitude-degree. Measurements are local
approximations. Hotspot polygons are convex; buffered context uses sampled convex
offsets. This is not a general-purpose geodesic buffer implementation. Arbitrary
nonconvex user areas are conservatively enclosed by a convex buffer. Production must
use authoritative spatial contracts and topology validation. Self-intersection and
complex-hole editing are outside this prototype.

Thermal values are illustrative LST in °C. Optical NDVI is unitless. No air temperature,
UTCI, real canopy, population, shadow or intervention-effect values are generated.
Transparent thermal cells retain a null and QA reason. Historical cover is a labelled
2021 illustration, not contemporary vegetation evidence. No building has a height.

## Bounded production pattern

Reuse the existing project/AOI/publication identity, in-flight bounded transport,
scoped tile routes and selected-feature contracts. Hover should remain client-side
over currently rendered tiles. Click should fetch the exact selected record once;
cancel obsolete requests. Debounce viewport queries, bound feature lists and never
refetch the entire study on pointer movement or mode switching. Production state
must include observation IDs, QA/lineage, scope and release limitations. Do not use
the prototype fixture schema as a replacement for authenticated API contracts.

The browser suite is authored at [prototypes/verify.cjs](prototypes/verify.cjs).
Its presence is not evidence it ran successfully; see [VERIFICATION.md](VERIFICATION.md).
