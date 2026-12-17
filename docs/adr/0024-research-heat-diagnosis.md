# ADR 0024 — Evidence-based research diagnosis with unavailable driver inference

Date: 2026-12-05. Complete the preserved TH-016 foundation under ADR0019 after
targeted TH-012-S evidence improvement. Do not change scientific acceptance.

Use the existing authenticated, project/AOI/component-scoped HeatProfileController
and immutable published sources. A read-only diagnosis route delegates all source,
geometry, purpose and membership checks to that boundary, then returns separately
dated descriptive LST/NDVI findings, mapped spatial co-occurrence and missing inputs.
ASSOCIATED spatial co-occurrence means mapped objects intersect a metric hotspot
context; it does not quantify a thermal driver or imply causality, occupancy or cooling.

The real profile explicitly disables paired inference. Preserve that flag and
return a null vegetation/heat coefficient with PAIRED_INFERENCE_DISABLED. Even a
true flag cannot supply reviewed paired samples or a method. Predictive-model
MAE/RMSE/bias/median-baseline comparison remain null because suitable training and
spatial/date holdout evidence is unavailable. The scientific addendum schedules
spatial regression later (ALG014); do not fabricate model performance or fit a
driver model to separate-date component summaries. A future scientifically
supported implementation requires appropriate evidence and A03 evaluation.

Every finding retains original metric support/QA/date/unit. The diagnosis carries
the complete trusted profile and product provenance/manifest digests/limitations.
Mapped zero remains zero with unknown completeness; missing measurements remain
null with reasons. Scientific and operational release continue to fail closed;
query strings cannot supply approvals or enable paired inference.

The selected hotspot, AOI and buffer remain shared across all questions. React
shows loading, partial/missing, evidence and retry states with an accessible text
alternative. No database migration, source processing or persistent analytical
dataset is needed. TH-016 completion means the tested research engineering slice,
not acceptance of scientific associations, a predictive driver model, validation
or release. TH-012-S remains blocked independently.
