# ADR 0011: Observed Landsat LST on the approved 100 m grid

Date: 2026-12-04. Status: accepted for engineering; result review PENDING.

Use the acquired original Landsat C2 L2SP ST_B10 and its exact QA_PIXEL,
QA_RADSAT, ST_QA, ST_CDIST and MTL set. Require project membership, exact active
study approval and one unambiguous product version; never mix QA from different
products. Both source STAC and original MTL must confirm scale 0.00341802,
offset 149 K. Rasterio reads raw uint16 DN, and the conversion to Celsius is
applied once. DN zero is missing, not zero Celsius. Preserve negative values.

LANDSAT_LST 1.0.0 reuses durable fenced jobs, cancellation, retries, independent
output verification and atomic manifest/catalogue publication. Python never
mutates control tables. Every original is rehashed before processing. Derived
assets are explicitly marked DERIVED_SCIENTIFIC_OUTPUT and retain original hashes,
approved geometry/version, UTC and Asia/Dubai acquisition time, unit, scale,
software versions, QA parameters, algorithm and PENDING result review. Source
approval is not scientific validation.

The EPSG:32640 100 m grid has stable origin (0,0). Transform native pixel corners
into that CRS and intersect their planar footprints with the exact approved AOI
and grid cells. Accumulate area and temperature in float64. Water contributes
only to water coverage, never temperature. Apply fill/cloud/cirrus/dilation/
shadow/snow/saturation/terrain, ST uncertainty and cloud-distance masks. Native
thermal sampling remains approximately 100 m despite 30 m delivery pixels.
Transforming pixel corners is a planar footprint approximation, not a model of
the sensor point-spread function or a correction for all coastal mixing.

Require 70% valid land area within each AOI cell by default. Exclude partial AOI
boundary cells by default to conservatively flag coastal/boundary mixtures.
Both thresholds/policies and QA limits are configurable and recorded. Historical
reclamation and interior mixed pixels remain uncertain; there is no fabricated
historical coastline reconstruction. No matched anomaly, persistence, air
temperature, UTCI, causal effect, cooling or independent validation is implied.

Output Float32 GeoTIFF LST, valid-land fraction, categorical missing-reason raster,
JSON cell metrics and summary. Missing temperatures are IEEE NaN in raster and
JSON null with an explicit reason. Fractions have unit 1; reason codes have unit
class; temperature is degree Celsius. Preserve QA original bytes and hashes.
These are tiled GeoTIFFs; COG overviews, scientific layer serving and map integration
belong to TH-010 and are not claimed here.

Processing is bounded to 512-pixel native windows, 250,000 output cells and
10,000,000 native AOI pixels. Download each original with declared-size/hash bounds.
Poll the live lease between transfers and rows. Output statistics describe
accepted grid observations, with no validation or operational heat-risk inference.

Report both QA-valid land area and accepted grid area. A run with accepted cells
but insufficient study-area coverage is PARTIAL; a run with none is explicitly
NO_VALID_OBSERVATIONS. Default boundary exclusion does not modify the approved AOI.
