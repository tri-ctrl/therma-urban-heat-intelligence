# Map layer catalogue

All layers use the exact selected project/AOI/publication. Availability is based
on actual published inventories, never on anticipated algorithms.

| Group / layer | Data/rendering | Class and restrictions |
|---|---|---|
| Study boundary | Immutable AOI WGS84 polygon | Approved geometry/version; no measurements implied |
| Surface temperature / LST | Existing COG; fixed 20–65°C, native ~100m, analysis 100m | OBSERVED overpass skin temperature; review pending |
| Thermal QA | Existing MVT grid | Exact accepted coverage/missing reason; no color-derived values |
| Vegetation / NDVI | Existing COG; fixed −1…1, optical 10m/QA20m/analysis100m | OBSERVED independent optical date; pairing unapproved |
| Optical QA | Existing vegetation MVT | Exact valid fraction and missing reason |
| Historical WorldCover | Published cell class fractions | MODELLED **2021 historical context**, never contemporary canopy |
| Persistence | Published PostGIS cells | ASSOCIATED exploratory urban-relative sampled-date persistence; not validated change |
| Hotspots | Published PostGIS components | Stable component IDs and existing profile, review pending |
| Urban objects | PostGIS MVT with stable UUIDs/category filters | Current retained OSM snapshot, ODbL/OpenStreetMap attribution; completeness/occupancy unknown |
| Buildings/roads/paths/parks/other | Categories of selected catalogue | Tagged records only; height/canopy/feasibility unknown |
| Schools/hospitals/bus stops | Category-filtered selected catalogue | Mapped facilities, no personal heat-risk inference |
| Spatial support | Existing service requested/clipped metric geometry | Direct/100/300/500m; outside AOI unavailable |
| Intervention | Exact immutable proposal geometry/version | USER PROPOSAL; footprint is not shadow/cooling |
| Shadow/population/impact/comfort | Unavailable | Missing adequate inputs/approval; null with explicit reasons |

Manager exposes visibility, opacity/order, zoom, legend, source/date/scientific
status, missing reasons and scale limits. Large urban catalogues are not fetched
in full. WMS/WMTS are visual context only, never numerical measurements. Registry
shows street/imagery only when approved suitable sources are configured. Default
local light/dark backgrounds require no external network or tile redistribution.
