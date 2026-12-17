# Follow-on capability inventory — no implementation authorization

2026-12-12. Prepared while human exposure awaits roadmap definitions; human
exposure is not implemented. References below locate existing completed
engineering, not newly pending tasks. TH-033–046 are absent, so future eligibility
and exact task mapping are unknown. No new task IDs or tracker are introduced.

| Capability | Existing implementation | Missing data | Missing engineering | Scientific dependencies | Existing reference / next eligibility | Future acceptance |
| --- | --- | --- | --- | --- | --- | --- |
| Urban morphology | OSM footprints, categories and clipped union context | Dated suitable footprints/land use and completeness | Support-aware morphology profiles | Metrics/vintage review; association is not causation | TH-013–016 reuse; future task unknown | Independently verify geometry, deduplication, CRS, support and nulls |
| Building heights / DSM | Generic custom semantics and explicit unavailable-height path | Licensed suitable heights/DSM, vertical datum/date/uncertainty | Import, alignment, QA/publication | DATA-HEIGHT-FORCING UNAVAILABLE; coarse DEM is not street DSM | TH-005/021 reuse; future task unknown | Vertical semantics, ground/surface separation, alignment/reference checks |
| Vegetation / canopy | NDVI and historical WorldCover 2021 | Suitable canopy/crown/height/transmissivity and contemporary reference | Canopy adapter/metrics | NDVI or land-cover cannot establish canopy | TH-011/015 reuse; future task unknown | Actual canopy support/vintage, QA, uncertainty and held-out reference |
| Environmental forcing | Retained NOAA/POWER review evidence | Adequate station siting/instruments/heights, weather/antecedent series; authorized ERA5-Land if required | Approved ingestion and temporal QA | TH-012-S BLOCKED; no silent source substitution/tolerances | TH-012 evidence / TH-021 reuse; qualified decisions missing | Units/times/QC, representativeness and justified interpolation |
| Solar exposure | Pinned geometric solar-position service/fixtures | Suitable geometry/heights and radiation/optical inputs | Receiver/surface exposure metrics | Solar position is not shade hours or Tmrt | TH-021 reuse; geometry/forcing unmet | Position/geometry fixtures plus real input and applicability evidence |
| Dynamic shadows | Missing-height/low-sun paths; no real shadow job | Verified obstacle geometry/canopy and forcing | Bounded ray casting/time/publication | Geometry/forcing gate and suitable independent comparison | TH-021 reuse; real execution ineligible | Occlusion, low sun, receiver support, time step and real comparison |
| Pedestrian shading | Retained pedestrian paths/buffers | Receiver/path widths, shade obstacles and suitable dates | Segment/time shade aggregation | Shade is not occupancy or personal dose | TH-014/017/021 reuse; future task unknown | Path coverage, duration, geometry QA, missing context and comparison |
| Intervention feasibility | Candidate rules, required checks, immutable proposals | Permissions/utilities/water/maintenance/costs | Constraint-backed feasibility profiles | Missing constraints prohibit feasibility; cooling disabled | TH-019/020 reuse; future task unknown | Actual constraints, assumptions, missing-input denial and version evidence |
| Scenario comparison | Footprint/overlap and assumed costs | Verified costs/date and paired forcing/calibration | Supported comparison metrics | No temperature reductions without applicable calibration/review | TH-022/032 reuse; future task unknown | Exact baseline/proposal, union, costs, missing inputs and release denial |
| Geographic prioritization | Deterministic MCDA/sensitivity; unranked missing inputs | Supported population/access/benefit/cost and policy weights | Geographic aggregation/explanation | No silent renormalization, personal risk or fabricated ROI; C/S/V/R | TH-023/031 reuse; future task unknown | Fixed normalization, reproducibility, missing policy, sensitivity and scope |

Next action is still human exposure roadmap resolution and then approved F2, not
implementation of this inventory. No exact next eligible pending task exists in
the current tracker.
