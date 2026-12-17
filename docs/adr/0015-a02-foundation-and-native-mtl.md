# ADR 0015 — Missing-safe A02 foundation and native Landsat metadata

Date: 2026-12-04. TH-012 remains IN_PROGRESS; no production hotspot or persistence
result is enabled. TH-011 is complete and its published observations are preserved.

A02 must count unique acquisitions and distinct observation dates, rather than
analysis run IDs. Normalize timezone offsets before deduplication, reject conflicting
versions, keep explicit nulls and negative/zero temperatures/anomalies, and require
the same ordered stable grid, clipped cell areas, geometry hash, sensor, approved
summer season and acquisition-hour group. These checks do not establish weather,
coastal-distance, elevation or contemporary land-cover matching.

Use projected clipped AOI area for scene coverage. The actual original 708 accepted
thermal cells occupy 79.20926791133243% of the approved AOI; counting 708/1,055 cell
IDs would incorrectly dilute coverage with small boundary fragments. Reference
cells must be full 100 m cells, with at least 30 accepted cells and 70% valid
coverage. Preserve inadequate-reference reasons separately from source nodata.

An explicitly selected urban-relative median is the A02 alternative reference and
must never be labelled nonurban SUHI. A genuine matched reference requires separate
scientific approval and sufficient contemporary matching evidence. WorldCover2021
historical context does not provide that evidence for summer2023–2026.

Persistence needs at least five valid unique observations on five distinct dates
per cell. The foundation uses threshold3 K, persistence0.6, eight-neighbour
components of at least three cells and deterministic date-block bootstrap(seed42),
never spatial-pixel resampling. Insufficient observations give null with a reason.
The current real one-scene preflight consequently has zero persistence values.

Four additional same Landsat9/path160/row043 dates were found in a complete public
catalogue query for the unchanged approved summer2023 scope. Initial real jobs
failed. Safe asset-name/HTTP-code diagnostics established a provider defect:
advertised MTL JSON returns404; the native MTL XML for the same scene returns200.
Signing requests also returned429 in a read-only diagnostic; bounded retry/backoff
remains in use. No credentials are missing or requested.

Permit native MTL XML only when the advertised MTL JSON request returns404 and
the same STAC item advertises XML. Preserve the actual XML bytes, asset name,
checksums, URL/licence, original-metadata role and explicit JSON404/fallback record.
Never manufacture a JSON original or substitute defaults. Reject partial206,
redirects, denied access and missing raster assets as before. Runtime failure
messages include only safe source names/HTTP codes, without signed URLs or bodies.

A01 verifies one original metadata format, JSON or XML, unambiguously. XML is
UTF-8, at most1 MiB, has the expected root and exactly one surface-temperature
parameter group and each required coefficient. DTD/entity declarations, malformed
encoding, duplicate or missing coefficients and incorrect/nonfinite scaling fail
closed. DN scale0.00341802/offset149 K, Celsius conversion, QA, aggregation, original
grid and A01 scientific method/version remain unchanged. A regression proves exact
result and cell-JSON equality between native JSON/XML representations. Existing
JSON originals and all 708 accepted original thermal cells are untouched.

References checked:

- [USGS native Collection2 Level2 metadata formats](https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products)
- [USGS surface-temperature scaling](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature)

The native-XML retry jobs must pass actual original-byte/native-QA publication
before their observations count. A02 still requires real multi-scene processing,
comparability evidence, durable publication, database/API integration and relevant
acceptance. No scientific independent validation is claimed.
