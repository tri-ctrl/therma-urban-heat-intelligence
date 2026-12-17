# Building data completeness — retained Al Reem inventory

Read-only audit, 2026-12-15. Engineering evidence, not independent validation.
Exact catalogue `02a65d64-32ea-4350-bafc-fec62d6e195f`; approved AOI version
`6862c7ae-8381-586d-9c82-f9b828eeca1c`. Source snapshot 2026-12-03T23:00:51Z.
Original context SHA256 `ef76f743c81fe3b6397efab2c2623569feb960e112ee64ddaf3b4bb752a62d18`.
Raw audit and independent reproduction: `.artifacts/urban-morphology-2026-12-15/`.

| Actual retained support | Result |
| --- | ---: |
| All urban objects | 5,048 |
| BUILDING-tagged records | 193 |
| Valid building footprint multipolygons | 192 |
| Building-tagged point, excluded from footprint metrics | 1 |
| Invalid building geometries | 0 |
| Distinct stable UUIDs / source IDs | 193 / 193 |
| Authorized AOI area, EPSG:6933 | 8,930,273.93 m² |
| Clipped footprint area sum | 658,388.33 m² |
| Clipped footprint union | 621,389.80 m² |
| Overlap removed | 36,998.53 m² |
| Mapped built-up ratio | 6.95824% of AOI support |
| Mapped record density | 21.49990 / km² of AOI support |
| Footprints crossing AOI boundary | 1 |
| Explicit source height | 78 / 192 (40.625%) |
| Height unknown | 114 / 192 |
| Building levels available | 87 / 192 |
| Levels present, height absent | 14 |
| Height present, levels absent | 5 |
| Height-supported footprint union | 248,009.99 m² (39.91214% of footprint union) |
| Source height min / median / mean / max | 8 / 96 / 104.48718 / 292 m |
| Supported base and top for extrusion | 72 / 192 |
| Known height, missing explicit elevated base | 6 |

Building identities are preserved UUIDv5 values from exact OSM type and ID. Geometry
coordinates are WGS84; there is no documented uniform footprint resolution,
positional accuracy or independent building-use verification. Source names exist
on102 of 193 tagged records. Source tags include a construction reference, abandoned
building tag and resurvey request; these are retained, not silently resolved.
Inventory completeness is UNKNOWN. Mapped built-up ratio is a footprint coverage
metric, not a percentage of buildings captured. Missing mapped objects do not prove
absence; records may represent overlapping structures rather than distinct physical
buildings. Counts are distinct source records; areas use their union.

All 78 height tags are parseable:77 numeric defaults in metres and one `15 m` tag.
The source defines building height relative to local ground, including the roof;
it is not elevation above sea level. Measurement method and uncertainty are not
supplied for these records; geodetic datum/terrain is unknown. These are explicit
source heights, not verified measurements. [OSM height semantics](https://wiki.openstreetmap.org/wiki/Key:height).

Four records have explicit `min_height`; six other height-tagged records specify
positive `building:min_level` without an explicit base height. Their top height
remains reported but extrusion is disabled. No base exceeds its recorded top.
Levels remain separate source attributes; no conversion to measured metres is made.
No modelled or levels-inferred heights were introduced. [Minimum height](https://wiki.openstreetmap.org/wiki/Key:min_height),
[building levels](https://wiki.openstreetmap.org/wiki/Key:building:levels).

No acquired DSM, DTM, elevation or height raster exists in the inspected registry.
Ten uploaded building-height fixtures belong exclusively to SYNTHETIC projects;
they are excluded from this REAL study. No REAL uploaded height/elevation dataset
was found. No new height source was investigated or integrated: existing partial
source heights are sufficient for initial local visualization, with unknown support
explicit. No download, purchase, DEM substitution or DSM-minus-DTM calculation.

Original source attribution is © OpenStreetMap contributors; regional extract by
Geofabrik, ODbL-1.0. Local adaptation/visualization is allowed with attribution;
derivative database redistribution carries licence obligations. No external release
is enabled or approved. [OSM copyright and licence](https://www.openstreetmap.org/copyright).
Source snapshot is 2026; retained thermal/optical observations are 2023. Neither
historical alignment nor independently validated geometry/thermal conclusions is claimed.
