# ADR 0027 — Versioned object-specific research screening

Date: 2026-12-05. Implements TH-019 under ADR0019; no scientific gate changes.

ALG-009 screens individual retained OSM objects intersecting the selected hotspot
and metric context. Rules match explicit mapped categories, never thresholds derived
from missing canopy, population or vegetation/heat coefficients. Versioned classpath
configuration contains rationale, assumptions and required checks. Its exact SHA-256,
version and selected rule IDs accompany every result. Allowlisted selection is
configurable through the API and UI; unknown versions or IDs fail closed.

Four research rules screen path/park canopy, bus stop shade and roof materials.
These are candidate categories from A06 and the addendum, without scientific or
policy endorsement. Categories can overlap. Stable candidate identity combines
component, mapped object and rule. Source identity, original WGS84 geometry and
clipped metric area/length remain separate. The existing scoped context SQL provides
deduplication and AOI intersection. Bounded UUID object pagination limits memory;
no mapped match never implies absence. Cross-run joins include project and run.

All height, canopy, water, maintenance and site feasibility checks are UNKNOWN.
Required source descriptions and machine-readable reasons explain these gaps.
Feasibility, water demand, maintenance and temperature reduction remain null.
No current endpoint accepts client assertions as approval or scientific evidence.
NDVI cannot supply canopy; geometry cannot certify site suitability. Cooling,
population benefits, causal explanations and personal heat risk are unavailable.

The controller obtains the trusted selected profile before querying objects.
Full thermal/vegetation dates, QA, context coverage, manifest hashes and original
source summaries propagate unchanged. The profile backend rejects restricted release;
the UI additionally labels research, review PENDING and validation NOT_PERFORMED.
No new migration, source ingestion or scientific processing is needed.
