# Next candidate — geometric solar and partial shadow simulation

Prepared after owner-approved vegetation/canopy engineering, 2026-12-16.
Scope only: no shadow simulation, shade duration, cooling prediction or scientific
execution is implemented or authorized by this document. No new roadmap task IDs.
A subsequent owner request must explicitly bound engineering and execution.

Reuse the existing urban morphology evidence, vegetation profiles, authorized
study identity, metric geometry, retained solar-position utilities and single
React/MapLibre workspace. Do not acquire another height source or infer geometry
from NDVI without a separate scope. Rendering eligibility is not scientific validity.

| Input or object | Available support | Required treatment / gap |
| --- | --- | --- |
| Buildings | 192 valid retained footprints, 78 source-reported top heights. 72 have supported base/top for current extrusion. | Only these 72 are potential partial geometric casters, subject to topology/source checks. Heights are relative to local ground, with unknown measurement method and accuracy. They are not a complete or validated 3D model. |
| Unknown building heights | 114 footprints have unknown heights. | Preserve unknown-height occluder footprints and an explicit incomplete-support mask. Their shadow contribution is unknown, never zero or an assumed average. |
| Remaining known heights | Six source-reported tops have unsupported elevated bases. | Exclude from supported casters until an explicit compatible base is available; do not convert minimum levels to metres. |
| Building geometry | Stable OSM identities and polygon geometry; overlapping footprints/parts exist. | Define roof/base/part semantics, overlap and vertical topology, receiver surfaces and positional uncertainty before interpreting physical shadows. A tagged point is not a footprint. |
| Vegetation | 11 explicit vegetation-tagged polygons; 23 park plus three garden polygons as separate context. | No individual trees, crown geometries, crown diameters, vegetation heights, foliage/transmissivity or validated urban canopy. These polygons are not eligible tree/canopy casters. NDVI and WorldCover tree class do not substitute. |
| Optional canopy product | Only ETH Global Canopy Height2020 investigated; modelled10m height tile indexed over AOI, not ingested. | It does not supply individual crown geometry; actual valid AOI pixels, local accuracy and acquisition dates unverified. No automatic adoption or per-tree assignment. |
| Terrain | No retained suitable DSM/DTM or verified local terrain/vertical compatibility. | A future flat-ground geometric experiment must expose this as an explicit assumption and an unresolved uncertainty. Unknown terrain is not an observed zero-elevation surface. No slope/terrain-shadow claims. |
| Solar position | Retained pvlib path, separate from shadow casting. | Exact latitude/longitude, UTC instant(s), explicit IANA timezone and conversion, calendar/date, solar convention (geometric/apparent), elevation/refraction/horizon assumptions and version required. Do not equate scene time with a proposed simulation time. |
| Time integration | No shadow-duration calculation currently. | Explicit start/end, step, integration convention, sun-below-horizon handling and numerical convergence fixtures. No temporal interpolation of observational vegetation/LST. |
| AOI and receivers | Exact authorized study or bounded temporary polygon; existing EPSG32640 metric context and EPSG6933 area support. | Preserve requested versus supported receiver geometry. Define analysis boundary and caster buffer as separate geometries. Require consistent horizontal/vertical units/reference. |
| External occluders | Retained exact-AOI catalogue may contain complete intersecting ways but has no complete surrounding inventory. | The AOI boundary is not a physical occluder boundary. Define maximum caster search distance from height and solar elevation, disclose missing exterior objects and edge uncertainty; never assert full solar access from missing records. |
| Dates and completeness | OSM snapshot2026, NDVI2023, WorldCover2021, WorldPop2020. Inventory completeness unknown. | Separate each reference time; no historical2023 configuration, validated change, whole-study shaded fraction or complete exposure claim. Population is not needed for geometric casting and remains restricted. |

An eligible later engineering slice could implement input eligibility and coverage
contracts, explicit solar/time controls, analytic synthetic geometry fixtures and
an experimental projection of the supported72building geometries onto an explicitly
assumed flat receiver. Label any output PARTIAL / MODELLED / LOCAL RESEARCH and
carry all unknown-height and boundary-occluder limitations. Document whether an
unknown object's footprint can be shown while its contribution stays null; no
absence inference, whole-inventory completeness, or eligibility of planting sites.
Physical study execution and interpretation need appropriate authority, reviewed
methodology, suitable inputs and validation. Do not silently run the retained REAL
study as part of implementing a future software contract.

Acceptance planning: independent analytic box/solar geometry fixtures, overlap/union
and clipping, self-occlusion/topology conventions, missing-height and edge masks,
timezone/UTC transitions, explicit terrain assumptions, exact-source authorization,
REAL/SYNTHETIC isolation, stale selection handling and one bounded local UI check.
No arbitrary vegetation crowns, zero-filled unknown objects, cooling/temperature
reduction, validated health-risk or intervention-benefit claims.

Preserve TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability DRAFT, source
licences, WorldPop redistribution/export guards, all datasets and both archives.
This is a recommended next scope, not permission to implement or execute it.
