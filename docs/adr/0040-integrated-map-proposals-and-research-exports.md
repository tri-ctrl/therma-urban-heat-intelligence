# ADR 0040 — Shared intervention map, scoped preferences and research export gate

Date: 2026-12-06. TH-032 owner-authorized research engineering.

Existing ScenarioCanvas publishes its drawing/baseline/proposal state to the shared
study provider. The primary MapLibre instance renders those geometries; inactive
analytical panels remain lazy. Standalone canvas behavior stays available for its
existing consumers. Temporary query drawing and proposal drawing are separate modes;
neither changes approved AOI geometry. Saved versions reopen from an authorized
bounded catalogue, restore exact immutable source/component/buffer identities and
use existing save/input-check/comparison services. Catalogues show latest versions;
predecessor comparisons preserve old definitions and show footprint/assumption changes
only. Server concurrency checks remain authoritative. No cooling/shadow/impact model
is enabled by drawing, saving, reopening or comparing geometry.

The proposal overlay participates in click overlap selection alongside published
features (maximum20 total). Selecting it revalidates the exact immutable definition
through the scenario API and opens Act without changing the camera. Unsaved drafts
remain in their current editor. Geometry displayed after reopen comes from the
authorized version response, rather than trusting a catalogue preview.

Persist only whitelisted display settings and stable references in browser storage,
scoped to subject/project/AOI. Validate ranges, known layer IDs and reference types.
No credentials, raw feature data or signed URLs are stored. Explicit stale references
remain visible and are revalidated against backend authorization; no source fallback.

GisExportController verifies membership, exact successful REAL source identity and
the existing analytical research-export policy. Scientific and operational release
remain backend-denied. Export content retains source manifests/QA/dates/units/native
resolution, selected component/proposal identity, attribution and limitations. Hashed
content uses the existing report envelope. Selected geometry is bounded and scoped;
no entire urban catalogue or original rasters are redistributed. Native source rights
and project restrictions remain in force. Tile-source map snapshots additionally
require administrator-confirmed exportAllowed; local background needs no tile rights.
Existing host allowlist/CSP gates remain independent, with no arbitrary backend fetch.

Client snapshot capture reads the actual primary WebGL frame during render into an
attributed PNG with research-only/source/date/unit/legend annotations. It does not
infer numerical values from colours. Limit capture to16million viewport pixels.
Printable views use the same authorized attributed capture and evidence; no physical
print, external publication or deployment is performed by the agent. Browser checks
must inspect actual downloaded files/images, not just click success.

Only after final GIS acceptance may a separate versioned3.0local research source
bundle be prepared. The existing2.0archive is protected from overwrite in the builder.
Original datasets/runs/approvals/old migrations/configuration/volumes and immutable
proposal versions must remain unchanged. TH-012-E COMPLETED/S BLOCKED/V NOT_PERFORMED;
policy DRAFT and original acquisition reviews/release restrictions are unchanged.
