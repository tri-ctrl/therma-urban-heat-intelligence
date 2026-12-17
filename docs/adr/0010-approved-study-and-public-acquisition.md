# ADR 0010: Exact study approval and public acquisition

Date: 2026-12-04. Status: accepted.

The user explicitly approved Al Reem proposal v1, OSM relation 4249069, all three
components (8.930274500 km²), EPSG:4326 input, EPSG:32640 analysis, 100 m grid,
June–September in 2023–2026. Canonical geometry SHA-256 is
`49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124`;
archived OSM bytes SHA-256 is
`0ad61981422914f9eee246a0b3dd33fe2a2828e5c291799bda872c0853b7e593`.
The approval script verifies archived OSM reconstruction, file hash, persisted
coordinates and full source provenance, then atomically creates the REAL project,
immutable AOI version and separate approval. Conflicts roll back. Original
proposal files and their historical PENDING labels remain unchanged. The current
decision is `docs/study-areas/al-reem-proposal-v1/approval.json` and
`therma.study_approval`. Approval of acquisition scope does not validate results.

Flyway V5 appends approval and acquired-asset tables in `therma`; V1–V4 and
`control.flyway_schema_history` stay in place. Application role, database, port,
passwords and existing volumes are retained. Python performs no application DDL
or control-table mutations. The Java control API submits, fences and publishes
REAL ACQUIRE 1.0.0 jobs using the existing retry/cancellation/outbox protocol.
Only project members can submit or inspect. A live attempt stages its result;
the science API independently rehashes the staged manifest and every asset before
Java atomically publishes the manifest and acquired-asset catalogue rows.

Microsoft Planetary Computer supplies public Landsat Collection 2 L2SP COGs;
Element 84 Earth Search supplies public Sentinel-2 L2A COGs. Full provider band
files and metadata are retained, without cropping/reencoding the originals.
Short-lived public Planetary Computer signatures are obtained only for transfer;
signed URLs are never persisted or returned. Preserve full unsigned STAC item,
collection licensing, sensor/times, CRS, grid, scale/offset, nodata and QA lineage.
Local SHA-256 plus full storage readback is mandatory. Verify upstream SHA-256,
Content-MD5 or simple public S3 ETag MD5 when supplied; explicitly record when no
upstream cryptographic checksum is available. An ETag alone is not a SHA-256.

Acquisition is deliberately bounded: one usable scene by default, ten requested
maximum, at most ten QA attempts, 600 MiB per asset, 3 GiB transfer budget, bounded
catalogue pages, sequential downloads, 512-pixel QA windows and three HTTP retries.
Public HTTPS connector hosts are allowlisted; redirects are rejected. Download
and S3 callbacks renew/check the live lease. Progress advances on verified stored
assets, followed by manifest validation, rather than simulated time. Duplicate
objects reuse a project-scoped SHA-256 key after verification; catalogue identity
includes source identity and content hash so changed upstream versions survive.

Landsat screening excludes fill, cloud, cirrus, dilation, shadow, snow, water,
saturation and terrain flags; uncertainty and cloud-distance limits are
configurable. Sentinel screening accepts SCL vegetation/nonvegetated land only.
Coverage is native-grid pixel-centre coverage against the exact approved AOI,
with water and invalid counts retained. Coastal mixed pixels remain uncertain;
this screen is not a 100 m scientific aggregation or validated coastline mask.
Insufficient observations produce an explicit empty result and retained evidence.
No LST computation, air temperature, UTCI, matched-reference anomaly, persistence,
canopy, causal finding, cooling estimate or scientific validation is implied.
Sentinel/thermal temporal pairing remains disabled until explicitly implemented.

OSM uses a bounded public Overpass read-only snapshot, not the editing API.
Preserve raw elements, query, ODbL attribution and base timestamp. This is current
mapping within the AOI bounding box; completeness and historical 2023–2026
alignment are unknown. The approved archived coastline is never refreshed by
this context adapter. OSM feature classification belongs to later tasks.

Provider references reviewed during implementation:

- https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2
- https://planetarycomputer.microsoft.com/docs/concepts/sas/
- https://registry.opendata.aws/sentinel-2-l2a-cogs/
- https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md
- https://operations.osmfoundation.org/policies/api/

The first live Azure transfer exposed a runtime gateway CA requirement. Reuse the
existing local build CA as a read-only runtime public-trust secret; load it into
Python's default SSL context. Do not disable verification or change `.env`.
Terminal failed attempts remain in job history. Corrected acceptance uses a new
idempotency suffix, preserving the original failed evidence and stored bytes.

Sentinel discovery optionally accepts `referenceDatetime` with an explicit UTC
or offset timestamp and `sentinelMatchDays` (default 15). Reject acquisitions
outside that tolerance when requested. Without a reference, record NOT_REQUESTED;
never imply thermal/optical temporal pairing. Temporal eligibility alone does not
authorize paired scientific inference. Source STAC scale/offset and BOA-offset
flags are preserved unchanged; no reflectance conversion is performed here.

Earth Search serves compressed JSON even with some clients' identity requests.
Bound decompressed bytes and never compare their length with compressed wire
Content-Length. A gzip regression covers this. The normal Overpass endpoint was
unreachable from this runtime; the public Kumi Overpass mirror passed a real
read-only request and is used explicitly. Record that endpoint, query, raw bytes
and OSM base timestamp. Request relevant building/highway/leisure/landuse/amenity/
natural/public-transport elements within the approved bounding box; no completeness
or historical attribution is inferred.

Both STAC collections expose a generic `proprietary` catalogue licence. Preserve
that raw field and the complete collection alongside separately cited source use
terms: USGS Landsat public domain and the Copernicus Sentinel legal notice. Do not
reinterpret the catalogue field as a prohibition or omit source attribution.
Authoritative references:

- https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products
- https://dataspace.copernicus.eu/terms-and-conditions
- https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice

The larger Overpass requests subsequently returned backend Unix-socket errors,
including at the operator's current Private.coffee endpoint. Do not substitute
invented features. A fallback downloads the public Geofabrik GCC regional PBF,
checks the provider MD5 and local SHA-256, verifies the published regional extent
covers the exact approved AOI, then uses native osmium to extract complete ways
within its bounding box and export GeoJSON. Preserve the entire original regional
PBF, extracted PBF, provider checksum, derived GeoJSON, header timestamp, native
conversion errors and lineage. The regional source includes outside-AOI data,
just as complete satellite scenes do; derived context also preserves complete
ways extending across its boundary. Completeness remains unknown. The approved
coastline is never changed by either adapter.

Geofabrik's canonical latest URL advertises an HTTP redirect to a dated file.
Inspect only that fixed provider's HEAD response, require its exact host and dated
GCC filename pattern, then construct an HTTPS download URL; never follow the HTTP
redirect. Verify against the separately downloaded provider MD5. Source-region
GeoJSON may be a plain geometry or Feature/FeatureCollection. Native subprocesses
inherit no application credentials, have 1.5 GiB address-space and CPU/file/time
limits, renew/check the lease while running, and preserve export errors rather
than silently claiming complete geometry coverage. The original data remain ODbL.

Additional primary references:

- https://download.geofabrik.de/asia/gcc-states/index.html
- https://overpass.kumi.systems/ (operator identifies its current Private.coffee endpoint)
- https://docs.osmcode.org/osmium/latest/osmium-extract.html
- https://docs.osmcode.org/osmium/latest/osmium-export.html

Real-region osmium extraction exceeded the 1.5 GiB address-space bound. Preserve
that bound and use native `osmconvert --complete-ways --hash-memory=256` for
extraction, then osmium for export. Verified original PBF and dated-source/MD5
cache are persisted before conversion; retries rehash cached bytes instead of
repeating public downloads. Keep export diagnostics and unknown completeness.
Final real acceptance passed with 6,337 exported features and preserved diagnostics.
Osmconvert reference: https://wiki.openstreetmap.org/wiki/Osmconvert .
