# ADR 0031 — Transparent priority screening

Date: 2026-12-06. TH-023 research engineering under ADR0019.

ALG0121.0.0 uses the approved addendum defaults0.40heat/0.35exposure/0.25feasibility.
All weights must be finite, nonnegative and sum to1. Metrics must already occupy
the fixed documented dimensionless0–1 domain. No empirical min/max normalization,
clipping or missing-metric renormalization is permitted. Missing mandatory metrics
leave score and rank null even if the corresponding policy weight is zero.

The public evaluator accepts1–20 distinct immutable proposal version IDs and policy
weights. It reads actual scoped TH022 comparisons; client scientific metrics are
rejected. AOI, source runs and context buffer must match; components may differ.
Exploratory mean persistence supplies the dimensionless heat indicator. Licensed
population and an approved exposure normalization are absent; exposure stays null.
Verified feasibility/site ratings are absent; feasibility stays null. Every current
real candidate remains UNRANKED. Assumed geometry/cost cannot fill these gaps.

Deterministic order is descending score then ascending version UUID. Equal scores
use that explicit ordinal tie break. Sensitivity reports the selected policy and
three documented single-criterion extremes, with min/max rank; mandatory missing
inputs remain unranked under every alternative. These are policy choices, not
medical risk, causal benefit or authoritative investment advice. Full comparison
and source evidence accompany the result. Backend release checks remain unchanged.
