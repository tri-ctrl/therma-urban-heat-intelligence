# UAE data acquisition and governance
## Source registry
Status: official USGS, NASA and UAE portal pages reviewed 3 December 2026; individual UAE layers, credentials, API calls and scene downloads not tested. Other links are candidate provider entry points. Do not interpret portal access as redistribution permission.

| Priority / source | Data and scale | Access / use |
|---|---|---|
| P0 USGS Landsat 8/9 | L2SP ST_B10, QA, ~100 m thermal / 30 m delivery | https://earthexplorer.usgs.gov/ ; https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature ; public, cite dataset |
| P0 Sentinel-2 | L2A 10/20 m optical, vegetation | https://dataspace.copernicus.eu/ ; account/API terms |
| P0 OSM | Roads, buildings, parks, amenities | https://download.geofabrik.de/ ; ODbL attribution and derived database obligations |
| P0 ESA WorldCover | 10 m land cover, 2020/2021 snapshots | https://esa-worldcover.org/ ; check release license; stale for new development |
| P1 NASA ECOSTRESS | ~70 m LST, irregular times, day/night | https://ecostress.jpl.nasa.gov/data/ ; Earthdata login, QA and geolocation |
| P1 ERA5-Land | Hourly weather background ~9 km | https://cds.climate.copernicus.eu/ ; account and dataset terms |
| P1 WorldPop | Modelled residential population, vintage-dependent | https://www.worldpop.org/ ; verify UAE coverage and license |
| P1 Copernicus DEM | GLO-30 surface elevation, not street DSM | https://dataspace.copernicus.eu/ ; verify terms |
| P2 Abu Dhabi SDI | Boundaries, land use, roads, buildings, public realm | https://sdi.gov.abudhabi/ ; catalogue, layer-specific access |
| P2 UAE national geodata | 1Map, Bayanat, environmental geospatial portal | https://u.ae/en/about-the-uae/digital-uae/data/geospatial-data-platforms ; follow official catalogue links |
| P2 EAD | Environmental observations, vegetation, research | https://ead.gov.ae/en/Research-Hub ; request data and permitted use |
| P2 NCM | Hourly station temperature, humidity, wind, radiation | https://www.ncm.gov.ae/ ; request historical station series and metadata; no open API assumed |
| P2 DMT | Building heights, DSM/LiDAR, shade assets, irrigation, pedestrian counts | https://www.dmt.gov.ae/ ; partner request, not confirmed public |
| P2 SCAD | District-level population and demographic aggregates | https://scad.gov.ae/ ; request compatible geography and privacy policy |

## Acquisition procedure
Create AOI and time window June–September 2023–2026; search Landsat L2SP intersecting AOI, inspect local acquisition time, select at least five usable scenes per comparison group, download ST_B10, QA_PIXEL, QA_RADSAT, ST_QA, ST_CDIST and metadata. Use official download or authorized STAC provider; no hardcoded expiring URLs. Discover Sentinel L2A within configurable temporal tolerance (default 15 days); if no suitable match, record mismatch and disable paired inference. Cache originals by checksum. Record failed searches and coverage; do not invent observations. Start with one scene and one small AOI before batch. For every provider implement discover, fetch, normalize, license metadata, retry/backoff and rate limit; credential references only. Test discovery and actual download separately.

## Custom input contract
User maps semantic type, band/column, unit, scale, offset, nodata, CRS, timestamp/timezone, resolution, QA mapping, license and access classification. Supported semantic types: surface_temperature, air_temperature, humidity, wind_u/v, radiation, elevation, canopy, land_cover, building_height, population_count, pedestrian_count. CSV requires coordinate columns or station ID, timestamp and units; reject ambiguous timestamps. Raster requires affine transform or supported geolocation; validate bounds, pixel count, CRS and finite values. Vector geometry validation and repair preview; preserve original. NetCDF requires explicit variable, time dimension and calendar. WMS/WMTS display only unless licensed numerical data are available; WFS/ArcGIS REST/OGC API Features import via allowlisted connector, pagination and CRS checks. Never extract temperature values from colored map screenshots. Store mapping as versioned reusable profile, preview histogram and sample records, require approval before compute.

## Partner request package
Ask NCM for hourly 2 m temperature, humidity/dew point, wind height/direction, radiation, station coordinates and QC flags. Ask DMT for approved DSM, footprints/heights, tree inventory, shade structures, sidewalks, bus stops, project dates and aggregate pedestrian counts. Ask EAD for environmental monitoring and validation partnership. Request coverage, vintage, license, classification, retention, redistribution and contact for each. Keep public and restricted data isolated. Field sampling requires applicable permissions; EAD Research Hub describes NOC requirements for physical sampling/interference.
