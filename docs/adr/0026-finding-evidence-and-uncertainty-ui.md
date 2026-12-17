# ADR 0026 — Finding-level authenticated evidence and separate uncertainty status

Date: 2026-12-05. TH-018 engineering under ADR0019 follows completed research
profile, diagnosis and exposure software. No scientific acceptance changes.

Use the actual server-provided finding evidence and AnalyticalProduct lineage in
reusable React details controls. Filter original manifest reads by the contributing
source run IDs for measurements. Missing-input findings expose the source context
and reasons, never a fabricated source for an unavailable measurement. All manifest
reads use existing same-origin authenticated `/runs/{id}/manifest`; no signed URL,
credential, public evidence endpoint or new approval system is introduced.

Keep product maturity, scientific review and independent validation separately
visible. State incompletely quantified uncertainty. Do not derive a confidence
percentage, rank or scientific acceptance from technical tests, bootstrap sampling
intervals, source count, task completion or classification agreement. Retain the
complete original source summaries/hashes and limitations. Support accessible
loading/error/retry and missing-lineage states, cancelling stale reads on source
replacement. Native dates, null reasons and original measurements are unchanged.
