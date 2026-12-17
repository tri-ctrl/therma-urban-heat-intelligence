# ADR 0013 — Explicit optical radiometry and 100 m NDVI foundation

Date: 2026-12-04. Task TH-011 is IN_PROGRESS; this foundation does not complete
land-cover, job publication, API or frontend acceptance.

Reuse the existing Sentinel-2 originals and their explicit per-band STAC scale,
offset and raw nodata. Reject missing radiometry and already floating/scaled
inputs. Apply offsets before NDVI. Raw DN zero is nodata; a computed NDVI zero
can be a valid observation. Preserve negative NDVI. Explicitly mask near-zero
denominators, QA water/cloud/shadow/snow/unclassified pixels and nonfinite values.
Negative reflectance is conservatively excluded with its own reason; no index
clipping substitutes a plausible observation.

Keep native red/NIR 10 m and native SCL 20 m provenance separate. Use categorical
NEAREST only to align SCL with optical input windows. Native-pixel NDVI contributes
to the approved EPSG:32640 100 m grid by exact projected area overlap. Minimum valid
optical fraction 0.7; exclude mixed AOI boundary cells. These optical QA counts are
separate from the 708 accepted thermal cells, which remain unchanged.

Bound source windows to 512×512, native AOI envelope to one million pixels, target
to 2500 cells, GDAL cache 64 MiB and one thread. This initial implementation rejects
unsupported grids/CRS instead of silently resampling scientific reflectance.

No canopy, impervious fraction, cooling, causal heat relationship or validated
land-cover inventory follows from NDVI or SCL. The local preview is UNPUBLISHED,
review PENDING, independent validation NOT_PERFORMED. SCL remains QA; dedicated
land-cover acceptance and production integration are still required.

Radiometry reference checked before implementation:
[Copernicus Sentinel-2 products](https://sentiwiki.copernicus.eu/web/s2-products).
The approved study window and AOI have not changed. No provider acquisition,
credential request, volume operation or external publication is needed for this
foundation.
