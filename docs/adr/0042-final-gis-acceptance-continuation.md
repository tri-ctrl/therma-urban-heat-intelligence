# ADR 0042 — Final GIS engineering acceptance continuation

Date: 2026-12-11. Status: accepted by explicit owner instruction.

The final GIS integration request supersedes ADR0041's earlier bounded stop after
M1. Continue M2–M9 reconciliation and outstanding M10 acceptance automatically,
using the existing schema-3 tasks and GIS acceptance plan. Original TH029–031
completion remains; TH032 stays in_progress until its applicable criteria pass.
Carry forward verified implementations and evidence; adapt Concept B browser
navigation and fix only demonstrated defects. No new product or science scope.

Retain Concept B authority, original scientific acceptance, four DB connections,
source/configuration/migration/volume protection and the protected 2.0 archive.
External licensed basemaps remain conditional on actual approved configuration.
Prepare a separate versioned local 3.0 research source bundle only after applicable
engineering acceptance. No commit, external publication or scientific promotion.

Final acceptance corrections reuse the existing components. Retain one in-memory
proposal draft per authorized study with exact source/candidate/version identity;
ordinary panel/navigation unmounts preserve inputs, explicit reopen/start/close clears
them. Keep the editor mounted behind a hidden inspector only while map drawing is
active. No draft geometry enters display preferences or immutable exports.

Use local published properties for concise hover titles and point highlighting;
clear hover on source change/mouse leave. The primary legend follows visible LST
and NDVI layers with their independent dates and units. Keep scientific domains and
source/native resolution unchanged. Initialize the printable view at its heading.
Permitted GeoJSON now carries the already verified product provenance, source
lineage, statuses and display legends; backend policy remains authoritative.

Record the final archive checksum in a sidecar outside packaged source to avoid a
self-referential checksum. The tracked S3 configuration is the unchanged public
local-development fixture and matches Compose development constants; private .env,
certificates, original datasets, volumes and authorization traces are excluded.
No new scientific execution, dependency, migration, pool/timeout or scope change.

Candidate exclusion inspection found an archived prototype smoke-trace ZIP under
docs/design, outside the usual .artifacts exclusion. Exclude browser trace archive
names from source packaging/verification while preserving explicit synthetic upload
ZIP fixtures and design reference PNGs. Existing trace and protected2.0archive bytes
remain unchanged. Packaging regression covers the observed trace location.
