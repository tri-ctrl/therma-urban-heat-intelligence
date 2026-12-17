# Vegetation and canopy data availability

Read-only reconciliation for VC1/VC3, 2026-12-16. Exact REAL project
`1bdc93b0-c696-5843-8a44-a30d7af9987b`, AOI version
`6862c7ae-8381-586d-9c82-f9b828eeca1c`. No source acquisition, publication, processing,
validation or migration. Retained manifests and original hashes remain authoritative.

| Indicator / retained source | Reference date, sampling and coverage | Licence / provenance and limits |
| --- | --- | --- |
| NDVI, Sentinel-2 L2A | One observation, 2023-09-30T07:02:46.869Z. Native red/NIR10m; SCL20m. Published100m grid:699/1055accepted cells,78.20237% accepted grid area. | Copernicus Sentinel legal notice; modified data / COG conversion Element84 attribution. Run3108ed3c-64b2-44ed-9ba6-ba0f1b7f70de; red/NIR/SCL original SHA256 in retained inventory. Spectral index, never canopy extent, tree height, health or cooling. |
| WorldCover v200 | Reference2021, native1/12000degree sampling (nominal10m), N24E054. Native classified AOI fraction approximately100%; published accepted100m compositions:708/1055cells,79.20927% accepted grid area. | ESA WorldCover2021 / CC BY4.0 / modified Copernicus Sentinel data. Original SHA2560bf16fdd0eeb8edbe93bd0baf59986e81e15cde8d5448e1f969405aa6ea513f3. Historical modelled classes, not current observed vegetation or verified canopy. Geographic clipped estimates assume within-cell mixture; no subcell class positions reconstructed. |
| Explicit OSM vegetation tags | 11 polygons:10landuse grass,1landuse forest. Snapshot2026-12-03T23:00:51Z. Vector inventory has variable unknown positional accuracy/resolution and completeness. | © OpenStreetMap contributors; Geofabrik / ODbL1.0. Catalogue02a65d64-32ea-4350-bafc-fec62d6e195f, context SHA256ef76f743c81fe3b6397efab2c2623569feb960e112ee64ddaf3b4bb752a62d18. Tagged geometry only, not a verified contemporary vegetation survey. |
| Park / green-space context | 23park polygons plus three garden polygons,26records under the disclosed park/garden/recreation-ground definition. Same OSM snapshot; object edit timestamps retained separately. | Same ODbL provenance. May contain hardscape. Park area is separate from vegetation-tagged area and cannot establish canopy or planting suitability. Gardens were included when reconciling the exact implementation definition; they were not part of the original PARK category count. |
| Trees / canopy / vegetation heights | Zero retained natural=tree or tree_row objects, zero crown/canopy attributes/geometries, zero vegetation-height attributes. | Actual tree population/completeness unknown. Tree count, canopy area/fraction and vegetation height unsupported, null with explicit reasons. No3Dvegetation, inferred crowns or individual locations. |
| Thermal context | Existing selected individual Landsat LST observation, native thermal100m, accepted published100m cell footprints. | Original source/date/QA/hash retained per request; LST not air temperature/UTCI. Joint NDVI coverage is accepted-cell support, not an inferred common native QA mask or causal cooling. |
| Population / facilities | Existing WorldPop UAE2020 count allocation1.1.0 and retained OSM facilities;100/300/500m contexts. Native3arc-second population footprints with equal-area allocation. | Existing WorldPop product6514CC BY/possible ODbL redistribution ambiguity unchanged. Local values/analysis only; exports/releases disabled. Residential estimates are not facility users or occupancy. |

Unioned mapped area, AOI clipping, EPSG6933 ratios, historical class distributions
and exact-source geographic summaries are recorded in actual API evidence after
VC6. Original UTM processing coverage is distinct from new equal-area geographic
support. Missing/unaccepted/boundary cells remain unknown; valid mapped zero does
not prove absence, and historical class60bare/sparse is not assigned to vegetation.

The sole optional source investigation was
[ETH Global Canopy Height2020](https://langnico.github.io/globalcanopyheight/), with
[official ETH dataset / licence](https://doi.org/10.3929/ethz-b-000609802) and
[official tile index](https://langnico.github.io/globalcanopyheight/assets/tile_index.html).
Its N24E054 index footprint54–57E/24–27N contains this AOI. The published product is
10m modelled2020canopy-top height and uncertainty from Sentinel-2/GEDI learning,
under CC BY4.0 with dataset/article attribution (Lang et al.,2023). It is not
individual crown delineation or locally measured tree heights. No raster was
acquired: actual valid AOI pixels, exact acquisition dates, vertical accuracy and
urban applicability remain unverified. It does not meet the current crown/height
requirements; no second source was investigated. Independent vegetation engineering
continues while canopy remains unsupported.

Raw evidence: `.artifacts/vegetation-canopy-2026-12-16/retained-data-inventory.json`,
`garden-context-inventory.json`, `optional-eth-source/tile-index.html` and
`optional-eth-source/aoi-tile-metadata.json`. Original summaries/hashes/licence
metadata are retained without rewriting. Scientific review remains PENDING;
independent validation NOT_PERFORMED; comparability DRAFT. No external release.

Actual focused API evidence on the retained AOI measures14,552.833089m² explicitly
mapped vegetation (0.162960657%of8,930,273.929646m² support) and191,072.478007m²
park/garden union (2.139603774%). Definitions prohibit summing separate source classes as independent vegetation
totals. Vegetation summed-minus-union roundoff is-1.82e-12m², within
numerical tolerance; UI precision displays zero without changing analytical data.

For the retained2023-09-24LST and2023-09-30NDVI pair, mean LST44.187638°C on79.20929%
accepted support and mean NDVI0.06077349 on78.20239%accepted support are descriptive
regional summaries. Joint accepted-cell support is6,983,687.967138m² /78.20239%.
Historical accepted-cell classified area is7,073,606.449102m²; historical vegetation
class area estimate98,782.682217m² (1.39650%ofclassified support). These are separate
supports and dates, not canopy measurements, causal differences or validated change.
Exact source runs, date metadata, units, QA and hashes are in real-aoi-vegetation.json.
