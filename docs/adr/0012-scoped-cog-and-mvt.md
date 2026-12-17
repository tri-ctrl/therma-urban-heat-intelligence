# ADR 0012 — Scoped COG display preparation and PostGIS tiles

Date: 2026-12-04. Scope: TH-010, exact approved AOI and study unchanged.

Use `COG_PREPARE 1.0.0` in the existing leased/fenced job protocol to create three
immutable display COGs from an already published LST run. Preserve original LST,
QA, cells, hashes, grid, timestamps and review status. Continuous overviews use
AVERAGE; categorical overviews use NEAREST. Overviews are display products;
analysis remains on the original 100 m grid. No ingestion is repeated.

Run rio-cogeo 5.4.1 strict structural validation plus unchanged full-resolution
pixel/mask/grid/tag checks. The science API independently verifies stored COGs
and compares published vector attributes against original checksummed cell JSON
before Java atomically registers assets, PostGIS cells and the run manifest under
the live lease. Cancelled/stale attempts cannot register tile layers. Immutable
content deduplication can associate identical source bytes with an earlier run;
resolve exact hashes from the selected run's published manifest rather than
requiring every original catalogue row to belong to that run.

TiTiler core 0.24.2 / rio-tiler 7.9.2 fit the existing FastAPI/Rasterio stack.
Expose only fixed PNG tiles, a fixed comparable 20–65 °C display scale and nearest
map display. GDAL reads private S3 COG ranges using service credentials. No URL,
storage key, expression, arbitrary rendering parameter or signed URL is accepted
from the browser. Out-of-extent raster tiles are fully transparent.

Rendering is bounded to eight active tiles plus a bounded wait queue (32 total
requests, at most ten seconds waiting); normal multi-map bursts need not fail
immediately with 429.

Java verifies OIDC/project membership and published run ownership on every tile,
then calls the private tile service using service identity. Both responses use
no-store; no shared cache can bypass membership revocation. MapLibre attaches the
current in-memory bearer token only to same-origin scientific tile paths.

PostGIS uses ST_AsMVTGeom/ST_AsMVT with bounded tile coordinates, clipping,
zoom-dependent display simplification capped at 10 m, stable source cell IDs,
an expression GiST index in Web Mercator and parameterized scoped SQL. Stored
geometry and analysis remain EPSG:32640. Missing temperatures are omitted from
MVT attributes and retain a missing reason; JSON uses null. Empty MVT tiles contain
no fabricated features. The frontend also provides exact paginated cell values,
explicit QA, dates, units, resolution, fixed legend and evidence.

References consulted: [TiTiler COG routes](https://developmentseed.org/titiler/endpoints/cog/),
[GDAL COG driver](https://gdal.org/en/stable/drivers/raster/cog.html),
[PostGIS ST_AsMVTGeom](https://postgis.net/docs/ST_AsMVTGeom.html),
[ST_AsMVT](https://postgis.net/docs/ST_AsMVT.html).
Technical validation is separate from independent scientific validation, which
remains NOT_PERFORMED. No scientific approval, deployment or database reset occurs.
