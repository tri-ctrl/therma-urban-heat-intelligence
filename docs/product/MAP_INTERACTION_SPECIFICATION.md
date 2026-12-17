# Map interaction specification

The map is primary. Header selects study/mode; left panel discovers layers; right
inspector explains the selection; bottom ribbon selects actual acquisitions.
Panels collapse, resize and scroll independently. On mobile map precedes panels;
buttons and coordinates provide alternatives to gestures. Fullscreen retains tools.

| Action | Required result |
|---|---|
| Switch mode/question | Keep map instance/camera, study sources, selection and layer settings; mount only requested panel. |
| Choose source/date | Cancel obsolete requests; render exact selected publication; show pending comparability and independent optical date. |
| Toggle/reorder/opacity | Apply immediately to named analytical layers; preserve settings through basemap changes. |
| Click overlaps | Present bounded candidate identities; selecting one shows authoritative values and geometry. Never sample raster colors. |
| Hover | Local highlight only; no network requests. |
| Select list/table row | Same stable selection/highlight/inspector as map; explicit zoom button. |
| Choose context | Existing direct/100/300/500m service; distinguish requested boundary and clipped support. |
| Timeline play/step | Move through published timestamps only; no interpolation; announce date and coverage, pause on navigation/error. |
| Swipe/side by side | Independent selected observations, linked camera, fixed domains/units, dates and DRAFT comparability warning. |
| Draw/query/measure | Temporary labelled geometry; bounded coordinates/complexity, metric measurements, coverage and clear; never modify AOI. |
| Edit proposal | Shared map draw and coordinate editor; immutable save, explicit run, null missing outputs; browse/reopen versions. |
| Export | Request authorized research evidence; attribution, dates, legends/units and research-only limits included. |

Simple inspector shows identity, values/units, date, QA/support and missing reason.
Expert expands manifest IDs/hashes/configuration/raw evidence. A stale selected ID
stays visibly unavailable until the user chooses another record. Loading/retry,
empty and partial coverage are explicit and do not display prior-selection values.

Saved proposal browsing is bounded to the active authorized AOI. Explicit reopen
restores its immutable source/component/object/buffer references and opens Act.
The single map displays retained baseline, current proposal and predecessor.
Version comparison reports footprint changes and assumptions, with shadow/cooling
unavailable. Changing candidate/source clears the old draft with a save-first
notice. Export is disabled while a draft is unsaved or source context is mismatched.

Map preferences are scoped to member/project/AOI and validated on restoration.
An explicit stale observation does not select the first publication. The default
application entry is the authenticated connector; the synthetic illustration is
an explicit separate route. Printable output must contain a decoded actual map
capture and research evidence, including visible-layer legends and attribution.
