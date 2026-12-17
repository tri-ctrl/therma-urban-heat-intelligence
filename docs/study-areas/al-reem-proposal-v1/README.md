# Al Reem Island study AOI proposal v1

**Scientific approval: PENDING. Acquisition: NOT AUTHORIZED.** This is a real
geographic source proposal, separate from all SYNTHETIC projects and active REAL
AOIs. Technical geometry checks do not constitute scientific validation.

![Proposed Al Reem Island coastline group, scientific approval pending](map-preview.png)

| Property | Proposal |
| --- | --- |
| Place | Al Reem Island, Abu Dhabi, United Arab Emirates |
| Boundary source | [OSM relation 4249069](https://www.openstreetmap.org/relation/4249069), version 15 |
| Boundary meaning | Crowdsourced island coastline group; not an official administrative or cadastral boundary |
| WGS84 geometry | MultiPolygon, EPSG:4326, longitude then latitude |
| Components / coordinates | 3 closed outer polygons / 1,330 coordinates including closing vertices |
| Western / eastern longitude | 54.3909532° E / 54.4264172° E |
| Southern / northern latitude | 24.4719971° N / 24.5130073° N |
| Centroid | 54.408571066° E, 24.492787052° N |
| Estimated geodesic area | 8.930274500 km² on the WGS84 ellipsoid |
| Projected check | 8.938347982 km², WGS84 / UTM zone 40N, EPSG:32640 |
| Technical topology | PostGIS `ST_IsValid=true`, `ST_IsValidReason='Valid Geometry'`; nonempty |
| Alterations | None: no invented coordinates, repair, buffer or simplification |

The proposal preserves every outer component of the source relation. On the map,
component 1 is the 6.028376337 km² main mapped coastline (way 167730292 v24,
updated 2026-04-10); component 2 is 1.553763078 km² (way 636125377 v5, updated
2022-11-13); component 3 is 1.348135085 km² (way 331985534 v6, updated 2021-09-20).
The detached components are explicitly included. The source relation itself was
last edited on 2024-03-27; member/node revisions are newer and are preserved in the
raw response. This snapshot is not a reconstruction of the coastline during
2023–2026. Coastal reclamation, tidal conditions and mapping completeness require
review before comparing historical imagery. Open water between the polygons is
excluded; this geometry does not provide a matched nonurban thermal reference.

The proposed initial study window is **June–September 2023–2026**, consistent with
the saved project requirements, with one authorized Landsat L2SP scene first and
no persistence estimate until at least five suitable observations exist. Exact
scene availability, QA, coverage and Sentinel matching remain untested. OSM AOI
retrieval does not satisfy TH-007's real optical/vector adapter acceptance.

Files for review:

- [Exact WGS84 proposal and provenance](proposal.geojson)
- [All boundary coordinates](boundary-coordinates.csv), with component/ring/vertex indices
- [Raw OSM relation, member ways and nodes](source.osm)
- [Technical validation and area results](validation.json)
- [Vector map](map-preview.svg), north up in UTM 40N with 1 km scale and metric grid

The map renders only sourced geometry; unmapped surroundings are context canvas,
not inferred water classification. No remote map tiles or invented landmarks are
used. The complete raw response and canonical geometry have separate SHA-256
hashes recorded in GeoJSON properties. Canonical geometry uses sorted JSON keys,
ASCII encoding and no separator whitespace. The snapshot is licensed
**ODbL 1.0**, © OpenStreetMap contributors. Retain attribution and the
[copyright link](https://www.openstreetmap.org/copyright); distributed OSM-derived
databases must comply with the [ODbL](https://opendatacommons.org/licenses/odbl/1-0/).
No claim of official UAE endorsement or layer-specific government permission is made.

Reproduce checks and stage the same unapproved proposal idempotently:

```sh
python3 scripts/prepare_aoi_proposal.py docs/study-areas/al-reem-proposal-v1/source.osm docs/study-areas/al-reem-proposal-v1 --persist
```

The converter is bounded to 4 MiB input and this exact relation/closed-way format;
it fails on unsupported members, unclosed rings, swapped/out-of-area coordinates
or invalid topology. It preserves original bytes and coordinate precision. The
database row is `therma.aoi_proposal('al-reem-island-osm-4249069',1)`, pending only;
no active REAL project or AOI has been created. Explicit approval must identify
this exact boundary and study window before resuming TH-006 and TH-007. If the
review calls for a different boundary, preserve this version and create a new one.
