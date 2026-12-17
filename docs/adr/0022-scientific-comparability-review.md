# ADR 0022 — Versioned comparability review without scientific self-approval

Date: 2026-12-05. Engineering decision for the owner's explicit TH-012-S
automatable-resolution request. Scientific protocol and tolerances remain DRAFT.

Reuse COMPARABILITY_EVIDENCE_AUDIT and existing checksum-verified source grids,
native masks and weather originals. Add a bounded pure-Python policy evaluator
with lifecycle DRAFT, PENDING_REVIEW, APPROVED, REJECTED and SUPERSEDED. Required
scientific dimensions, numerical limits, units, rationale and references live in
versioned JSON. Unsupported tolerances remain null; no new production defaults.

Keep candidate outcomes separate from authoritative PENDING_REVIEW. Legitimate
acceptance requires a complete policy plus a server-owned trusted qualified-review
resolver binding exact policy, evidence and assessed metrics. No resolver/registry
is configured by this offline work. File labels or synthetic tests cannot supply
trust. Group evaluation requires five distinct dates and every unique within-group
pair; connected chains and favourable smaller subsets cannot bypass acceptance.

Prepare file-based review material in the existing scientific evidence workflow;
do not build an approval application. Preserve AnalyticalProductPolicy's backend
denial of restricted release and test forged policy labels. Actual qualified
review is distinct from independent validation; TH-012-V stays NOT_PERFORMED.

Run new QA/reference/date/weather/uncertainty sensitivity only as separate
unpublished candidates. The additional 5 km cloud-distance candidate is motivated
by the verified Laraby & Schott Landsat-7 publication; transfer to Al Reem/Landsat 9
is unapproved, and no published validation statistic is claimed for this study.
Observed weather breakpoints are empirical diagnostics, not numerical tolerances
drawn from the literature. Existing A01/A02 defaults and published outputs remain.

Preserve ADR 0019, all original task acceptance, schema-3 typed dependencies,
approved AOI/window, database migrations/checksums/configuration/credentials,
source runs and Docker volumes. The explicit current request prioritizes TH-012-S
investigation; TH-016 is reconciled as an unfinished unpublished foundation and
left intact. No source ingestion, production resubmission, deployment or commit.

Scientific result: unresolved comparability and conditional evidence deficits,
not accepted science. A reviewer may require additional actual data or exclude
dates; fewer than five qualifying acquisitions keeps TH-012 blocked. Qualified
review is therefore not established as the only remaining blocker.
