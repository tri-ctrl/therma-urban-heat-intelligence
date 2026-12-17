# Connected map workspace architecture

THERMA 3.0, ADR 0037. Existing Spring/PostGIS control plane, private immutable
artifacts, Python science services and same-origin COG/MVT infrastructure remain.
No scientific algorithms move to the browser.

## State and ownership

The authenticated project connector owns membership and immutable AOI selection.
The study workspace stays mounted across five modes. Its single study context owns
exact thermal display/source, optical, hotspot/catalogue, component/object and
proposal references, buffer and temporary query. Map camera is independent from
analytical panel mounting. Selections are typed by kind/run/stable ID; stale or
out-of-scope references display explicit unavailability and never fall back silently.
Default source selection is permitted only before the user has made a choice.

An authorized study snapshot returns bounded published source inventories and
readiness metadata in one short read-only transaction. All source references are
revalidated at the backend. No shared cross-user result cache is introduced.
A profile request reuses the existing spatial context calculation and returns
common descriptive evidence; inactive analysis panels mount only on navigation.
Client in-flight reads can deduplicate only with exact authenticated request identity;
cancellation detaches an obsolete consumer and aborts underlying work when unused.

## Rendering and interaction

MapLibre remains mounted as the primary viewport. Basemap layers are separate from
analytical sources and inserted below them. Changing background/source does not
reset style or selection. Scoped COG raster tiles use nearest display with fixed
20–65°C and −1…1 NDVI legends. Urban/persistence/component layers use PostGIS MVT;
small selected/requested/clipped/proposal geometries use bounded GeoJSON.
Tile authorization uses in-memory headers on same-origin paths, never URL tokens.

Click collects supported rendered feature identities, then one bounded backend
identify request returns authoritative values/geometry/source metadata. Hover uses
local feature state only. Inspector/table/list selections all update the same
context. Context support and query measurements are calculated in PostGIS metric
CRS/geography. Temporary geometry never writes approved study boundaries.

## Reliability and security

Keep Hikari maximum pool size four and existing timeouts. Avoid nested duplicate
profile/context reads by reusing common results and mounting only active panels.
No DB transaction is held while waiting for external HTTP/tiles or user input.
Membership and source/REAL/AOI checks precede every scoped query; research product
policy remains authoritative. Configuration cannot promote review/release status.

Basemap registry accepts only compatible sources with explicit attribution and
bounded safe allowlisted URLs. No arbitrary URL proxy, credential parameters,
private-network fetch or redirect path is added. Default offline styles work when
external imagery/licensing is unavailable. Browser persistence contains display
preferences and references only, scoped to subject/project/AOI; no tokens.

## Verification and continuation

See validation/GIS_ACCEPTANCE_PLAN.md. Baseline protection and exact runtime data
fingerprints are captured before code changes and compared after implementation.
No database destructive operation, reingestion, commit or external release is part
of this work. Source packaging has a separate 3.0 output path after acceptance.

TH-031 implements the GIS view boundary in GisController and BasemapController;
ADR0039 specifies actual query/rendering/security bounds. Administrator display
configuration uses additiveV11. Thermal date coverage now includes five display
publications from retained2023grids; four were prepared without changing source
pixels. No new source acquisition or scientific processing occurred. Exact original
fingerprints remain separately verifiable excluding those four new immutable runs.

TH-032 connects the existing ScenarioCanvas to this same map through typed drawing
state; no second intervention map is mounted in the workspace. Catalogue reopening
loads the exact saved definition and explicitly restores its source identities.
Editing an older or mismatched definition is denied until explicitly reopened;
immutable saves retain all earlier versions. Version comparison is geometry and
assumptions only. Selection changes abort obsolete reopen/export operations and
clear stale draft context; unsaved drafts must be saved or closed before export.

Browser preferences whitelist camera, known layers/order/opacity, panel layout,
basemap and stable observation/feature references. Subject/project/AOI scopes are
independent; no bearer tokens, credentials, signed URLs or raw geometries are
persisted. The root route opens the authenticated workspace; the old isolated
illustration requires `?demo=synthetic`.

GisExportController checks exact membership/publication/geometry/proposal identity
and the existing backend research policy before returning the hashed evidence
envelope. ResearchExports verifies UTF8 bytes and SHA256 before downloading, then
captures the actual primary WebGL frame with attribution, dates, units, visible
legends and research restrictions. A tile-source snapshot also requires configured
export rights. Printable views reuse the same loaded capture within the existing
CSP. No external proxy, physical printing or restricted release is introduced.
