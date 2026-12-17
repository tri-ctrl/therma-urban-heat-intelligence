# ADR 0020 — Read-only metric context from retained exploratory products

Date: 2026-12-05. Implements TH-014 under owner-authorized ADR0019.

Use existing successful A02 components, V9 urban objects and exact approved AOI;
no ingestion, source recomputation, new job or database migration. ALG-008 /
SPATIAL_CONTEXT1.0.0 returns deterministic read-only context with explicit source
run IDs, manifest SHA-256, full original summaries, configuration and limitations.

Buffers are0/100/300/500m in EPSG:32640. Zero means direct hotspot intersection.
Clip query support to the retained AOI; original crossing OSM ways stay immutable.
Deduplicate stable source IDs. For category metrics union polygon fragments for
area and source-line fragments for length. Polygon boundary contacts are not paths.
Category memberships overlap, so their metrics cannot be summed across categories.
Mapped zero is a mathematical count of retained records, not confirmed absence.
Data-support area fraction is separate from unknown OSM completeness(null/reason).

Use materialized region/object CTEs to avoid repeated GEOS expressions, bounded
pages and10s read-only transactions. Exact project/AOI/algorithm/success checks
precede geometry reads. No user-supplied CRS, SQL or storage URI is accepted.

AnalyticalProductPolicy caps current derived maturity at EXPLORATORY because no
approved scientific attestation registry exists. Full source summaries and hashes
remain in provenance; own and inherited limitations accompany the product.
SCIENTIFIC_RELEASE and OPERATIONAL_RELEASE fail at backend with409. Explicit
RESEARCH/RESEARCH_EXPORT are allowed; this is not an external publication endpoint.
A future attestation workflow must establish actual review/validation/release proof,
not infer acceptance from a manifest label or roadmap engineering completion.

React exposes selected component/buffer and accessible category/evidence views on
all six questions while retaining AOI selection. Simple/Expert views share values.
Original thermal, vegetation, hotspot, catalogue, approval and source records remain
unchanged. See validation/TH-014.md for actual tests, failures and final evidence.
