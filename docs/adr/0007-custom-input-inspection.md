# ADR 0007 — Private custom-input catalogue and structural inspection

Accepted 2026-12-03 for TH-005. No real observations or scientific validation are
created by uploading or inspecting a file.

Java owns dataset state and project authorization in the Flyway control schema.
The canonical initiate/finalize routes are supplemented by authenticated PUT of
original bytes. The browser calculates SHA-256 and declares size before upload.
The private Python service verifies size and SHA-256 again, stores original bytes
under a server-created UUID project/dataset key, and rechecks them before decoding.
No caller-controlled filesystem/object path, remote URL, bucket key or signed URL
is returned. Binary requests are limited to 32 MiB, with at most two in memory at
the API. Python accepts one active upload/inspection; metadata is capped at 64 KiB.
Nginx permits bounded 32 MiB API uploads while Java JSON remains capped at 1 MiB.

AWAITING_UPLOAD → STORED → READY or REJECTED is a structural state machine.
The scientific review status remains PENDING. Original upload bytes are immutable
and retained even when inspection rejects them. Finalization is idempotent and
serialized per dataset. A transient storage/parser-service outage leaves the
stored input retryable. Role and project checks reuse the TH-004 authorization
service; no project or realm role bypass is added.

The Python internal route requires a separate local service token. It is not a
public browser API; the development token is a Compose fixture. Native decoders
run as a non-root bounded child process with no S3, database or internal-service
credentials in its environment, a 25-second deadline, CPU/file/open-file limits,
restricted format dispatch and one concurrent decoder. An invalid file remains
quarantined in private storage. Production service identity and hardening remain
release/security work; no external deployment is authorized.

Require explicit semantic type, units, CRS, acquired timestamp with timezone,
scale/offset, nodata (or null with reason), QA mapping (or absence reason), licence,
access classification and band/field mapping. Preserve declared mappings, embedded
native metadata, byte checksum and inspector version separately. No scaling,
resampling, thermal inference, geometry repair or analysis happens during import.
CRS mappings accept explicit EPSG codes, reject remote references, and disable
PROJ network access in the decoder. Raster preview includes native mask flags and
a labelled sample histogram over a maximum 64×64 window; blocks above 16 MiB and files above
100 million band-pixels/32 bands are rejected. Native CRS, affine, resolution,
nodata, overviews, scale and offset remain visible. COG inputs are accepted as
GeoTIFF inputs; this task does not certify COG layout or produce tiles.

Vectors use native Fiona/GDAL with a driver allowlist; magic/inline preflight
rejects disguised virtual datasets and linked GeoJSON CRS before enumeration.
Validate topology, finite coordinates, geographic bounds, feature/position limits
and explicit layer/value-field mapping. GeoJSON is capped at 8 MiB; GeoPackage and
shapefile inputs remain within the overall 32 MiB limit. Archives are inspected
before any extraction: one flat shapefile, SHP/SHX/DBF/PRJ, 3–10 entries, safe names,
no links/devices/encryption/duplicates/unsupported members, at most 64 MiB expanded,
32 MiB per entry and ratio 100. No `extractall` or silent repair. Invalid bounded vector topology can return a
read-only `shapely.make_valid/2.1.2` repair proposal in the rejected inspection.
It is marked PROPOSED_NOT_APPLIED and requires review and a separate upload; the
original remains unchanged. Large proposals are omitted with a missing reason.

CSV iterates at most 100,000 rows and 100 columns with 8 KiB fields, explicit
coordinate-or-station/value/time mappings and timezone-aware timestamps. Preserve
zero/negative raw values; declared nodata/empty values become null with reasons.
Time ranges compare UTC instants, including fractional seconds. Previews and
ranges are structural raw-value summaries, never scientifically validated findings.

Rasterio 1.4.3 lacked a native CPython 3.12 Linux ARM64 wheel. The verified pinned
1.5.2 wheel is used with NumPy 2.2.6 and Shapely 2.1.2. Fiona 1.10.1 has no such
wheel and is compiled against Debian's native GDAL 3.10.3 in the pinned Python
base. Observed Rasterio wheel GDAL is 3.12.2. Python dependencies are exact-version
requirements/constraints; build/runtime checks exercise both native libraries.
These decoder libraries do not implement the later Landsat processing task.

References: [Rasterio window bounds](https://rasterio.readthedocs.io/en/latest/topics/windowed-rw.html),
[Fiona driver restriction](https://fiona.readthedocs.io/en/stable/fiona.html),
[GDAL cache configuration](https://gdal.org/en/stable/user/configoptions.html),
[Python ZIP traversal/decompression considerations](https://docs.python.org/3/library/zipfile.html).
