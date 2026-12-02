# Product requirements — 2.0
## Vision and users
Human-centric, map-first, question-driven decision support for planners, government executives, scientists and general users. Not an operational heat warning system. A single selected place persists across all questions. Simple view explains findings; Expert view reveals the same results, methods and limitations.

| Question | Required POC result |
|---|---|
| Why is it hot? | Observed LST, matched anomaly, persistence, land cover and potential associated drivers |
| Who is affected? | Aggregated residential population proxy, nearby schools, hospitals, bus stops and paths; no actual occupancy inference |
| What can we change? | Versioned object-specific candidate rules, constraints and evidence |
| What if we intervene? | Editable tree/canopy geometry, solar shadow area and hours, assumed cost/water; no uncalibrated cooling |
| Where should we invest first? | Transparent MCDA with adjustable weights and missing-data policy |
| Did the intervention work? | Before/after matched control workflow; synthetic test or historical evidence, no fabricated impact |

## Scope
Real Landsat L2SP, Sentinel-2 L2A, OSM, custom raster/vector; WorldPop and weather where available. Data Studio supports GeoTIFF/COG, GeoJSON, GPKG, zipped shapefile and CSV initially; NetCDF, STAC, ArcGIS REST, WFS/WCS adapters staged by availability. WMS visual only. AOI draw/edit, layer toggles, fixed legends, scene timeline, hotspot selection, context buffers 100/300/500 m, provenance and exports. Jobs support progress, cancellation, retry and recovery. Roles planner, analyst, reviewer, admin; project isolation. No GPU/SAM3, Kafka, Kubernetes, full 3D, CFD or real-time warning in mandatory POC.

## Targets (not measured)
Local initial load <=3 s, cached inspection <=1 s, indexed context <=2 s, cached tile <=500 ms on documented benchmark. WCAG 2.2 AA target, desktop/tablet/mobile, Arabic RTL readiness. Local offline after approved data download. Three pilot morphologies, initial Al Reem, central Abu Dhabi, Khalifa City. Summer 2023–2026 comparable observations; >=5 valid scenes per persistence estimate, 100 m grid, 70% coverage default. No claim of street-scale temperature precision.

## Release gates
Operational local stack; real thermal data and QA; context and evidence; actionable screening; scientific validation and documented limitations; stable government demonstration. Eight-week estimate is conditional on access and engineering capacity, not a guarantee.
