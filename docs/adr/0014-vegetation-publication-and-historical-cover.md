# ADR 0014 — Published NDVI and historical WorldCover context

Date: 2026-12-04. Extends ADR 0013 for TH-011 without changing the approved AOI,
summer study window, analysis grid, database configuration or thermal observations.

Use existing verified Sentinel red/NIR/SCL originals. Production VEGETATION 1.0.0
uses OPTICAL_NDVI 1.0.0 and its explicit radiometry and QA policies. NDVI remains
an OBSERVED unitless spectral index; the 100 m area-weighted grid does not imply
100 m native optical sampling. SCL remains QA. No NDBI, canopy, impervious fraction,
causal association, cooling or human-comfort inference is enabled.

The scientific baseline A03 and source registry explicitly permit ESA WorldCover
2020/2021 snapshots. Use the public v200 2021 N24E054 Map original as MODELLED
historical classification context. The study remains June–September 2023–2026;
2021 is a separate source vintage, not an expanded observation window. Persist
`historicalAlignment: false` and `studyPeriodInferenceEnabled: false` in source,
summary, canonical client and accessible UI. Never use these classes as a
contemporaneous matched reference or as evidence of land-cover change.

The fixed allowlisted HTTPS connector downloads one complete 22,587,750-byte
original once, verifies transfer length and hashes/stores/readbacks the bytes.
Its multipart ETag is retained as provenance and is **not** a verified plain MD5.
`upstreamChecksum: NOT_PROVIDED` remains explicit. Later runs reuse the registered
original. CC BY 4.0, attribution, DOI, source URL, product manual, vintage and
provider Last-Modified are retained. No account or spending is required.

Project every native geographic pixel corner into EPSG:32640 and intersect its
quadrilateral footprint with the exact approved AOI and stable 100 m cells.
This is categorical area aggregation, with no interpolated class codes. Nominal
10 m native sampling remains distinct from the actual 1/12000-degree grid.
Fractions use total clipped AOI cell area; source nodata, unknown class codes and
uncovered area never become classes. Exclude mixed AOI boundary cells and require
70% valid classified coverage for a cell result. Preserve partial coverage and
explicit null reasons. Tiny projection-edge residuals remain in uncovered area.
Map class availability does not supply pixel classification confidence or local
scientific validation. Tree-cover class area is not calibrated canopy fraction.

Use the existing lease, heartbeat, cancellation, retry, stale-fence and private
content-addressed storage path. The separate science API reproduces native NDVI
and class areas from the stored originals, verifies cell/summary JSON, exact
scientific raster pixels/masks/grid/tags and strict NDVI COG structure before Java
atomically registers assets, NDVI tile cells, V7 context rows and run manifest.
This gate is technical reproduction, not independent scientific validation.
Review remains PENDING; independent validation remains NOT_PERFORMED.

Reuse the scoped private TiTiler/rio-tiler and PostGIS serving architecture. NDVI
uses a separate fixed −1…+1 palette, named vegetation MVT layer, persistent AOI
selection, opt-in overlays and accessible paginated cell/evidence alternatives.
Existing LST endpoints, palette and original 708 accepted thermal cells remain.
No external deployment or operational scientific publication is performed.

Sources checked during implementation:

- [ESA data access and versioned downloads](https://esa-worldcover.org/en/data-access)
- [WorldCover v200 product manual](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/docs/WorldCover_PUM_V2.0.pdf)
- [WorldCover 2021 dataset and licence](https://doi.org/10.5281/zenodo.7254221)

Limit native windows to 512×512, source AOI windows to one million pixels and
analysis grids to 2,500 cells; use a 64 MiB GDAL cache and one processing thread.
Retain the existing job/publication/request byte limits and bounded tile queues.
