# ADR 0023 — Target scientific evidence gaps without promoting acceptance

Date: 2026-12-05. Owner explicitly requests targeted TH-012-S evidence improvement
and subsequent independent engineering continuation. Preserve ADR0019 and ADR0022,
all original scientific acceptance and all production data.

Reuse existing station/background observations, annual station archives, source
metadata and sensitivity outputs. Inventory both approved provider catalogues over
the exact four approved summers/AOI, without a cloud cutoff or thermal-result
selection. Read only four additional small native MTL XMLs to improve metadata
completeness. Do not download/process imagery without a documented scientific
selection rationale. Public anonymous signing may be used as in existing approved
acquisition; signed URLs remain in memory and never enter persisted evidence.

Keep discovery/native metadata, geometric footprint coverage, advertised raster
availability and actually QA-valid coverage distinct. New native timestamps and
valid coverage remain null with reasons where the originals have not been read.
Landsat8 is evaluated as a candidate product; the existing mixed-sensor A02 guard
remains unchanged. Landsat7 is recorded as incompatible with existing processing.

Extract precipitation groups only from retained ISD ADD sections, preserving
units/duration/condition/QC and original source hashes. Missing summer groups do
not imply dry conditions. No antecedent window/tolerance, irrigation observation
or station representativeness is invented. Avoid new source requests until a
reviewed scientific question identifies what evidence is necessary.

Reuse existing candidate classifications for exact membership/component overlap.
Comparisons with no common supported persistence have null agreement, rather than
interpreting empty components as observed absence. Do not rewrite prior evidence
or confuse method agreement with confidence or validation. Contemporary
surface-category robustness remains unavailable without adequate real membership.

Update the existing review package with all unresolved criteria, reviewer choices,
qualifications and collection order. E completed, S blocked, V NOT_PERFORMED; draft
policy and every pair remain pending. Then reconcile TH-016 and choose eligible
engineering by typed implementation edges; no renewed scientific approval is
required for independently authorized research software and missing-input paths.
