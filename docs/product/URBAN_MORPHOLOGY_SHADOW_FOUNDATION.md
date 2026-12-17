# Shadow simulation foundation — no simulation implemented

Prepared after local morphology engineering, 2026-12-15. No shadow, shade-duration,
solar-access or cooling predictions were executed or enabled. Existing geometric
solar-position utilities are retained; their existence is not shadow readiness.

| Required evidence/input | Current support and remaining gap |
| --- | --- |
| Building geometry | 192 valid retained multipolygon footprints; WGS84 coordinates and stable OSM identities. Variable unknown positional accuracy/resolution; inventory completeness UNKNOWN; overlapping structures and parts require explicit 3D topology rules. One building-tagged point cannot supply a footprint. |
| Heights | 78 source-reported top heights, 114 unknown; 40.625% of footprint records. Known-height union covers 39.91214% of mapped footprint union. Methods/accuracy unknown; none independently validated. |
| Elevated bases | 72 records have supported rendering bases/tops. Six known-height records have a positive minimum level but no explicit base height; no conversion is made. Rendering eligibility does not establish scientific 3D completeness. |
| Terrain / vertical reference | No REAL DSM/DTM or elevation asset. Source heights are relative to local ground; geodetic vertical datum and terrain are unknown. Current MapLibre visualization uses flat local ground. Never use elevation directly as height. |
| Raster-derived heights | Unavailable. Any future DSM-minus-DTM method needs compatible dates, alignment, CRS, vertical datum, ground definition, resolution, masks and quantified uncertainty. Coarse aggregate heights must not become measured building attributes. |
| Trees / canopy | No verified contemporary canopy extent/height, crown form, seasonal foliage/transmissivity or terrain alignment. NDVI and park polygons cannot substitute. Historical WorldCover is a separate context. |
| Solar geometry | Exact latitude/longitude, UTC instant(s), explicit timezone conversion, analysis date/window, calculation version and solar convention required. State geometric/apparent sun, refraction/elevation assumptions and horizon/terrain treatment. Reuse retained pvlib path only where its documented inputs/authority apply. |
| Geographic/time support | Exact authorized AOI or temporary support, metric projection, support outside the AOI, scene versus simulation dates, shadow receiver surfaces, temporal sampling/time integration and coverage/missing-data masks must be defined. 2026 OSM cannot establish 2023 building configuration. |
| Scientific/rights gates | Qualified methodology/review and applicable execution authority unresolved. TH-012-E COMPLETED; S BLOCKED; V NOT_PERFORMED; comparability DRAFT. Preserve source licences and population redistribution guards. |

Eligible next engineering scope is vegetation/canopy evidence and descriptive
context, as defined in the separate candidate. Future shadow foundations may add
explicit input eligibility and missing-data contracts, source-quality checks,
receiver-surface/topology requirements and test fixtures. They may not silently
assume unknown heights, terrain, crowns or canopy as zero/average values. Do not
compute a real study shadow/coverage total from the current incomplete inventory.

A later owner request must bound any simulation implementation and scientific
execution separately. Document uncertainty propagation, incomplete support,
boundary occluders, overlapping/vertical building parts and validation references
before interpreting physical shadows. Shaded area would still not establish an
uncalibrated temperature reduction, occupancy or personal heat-risk benefit.
