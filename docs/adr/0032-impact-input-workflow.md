# ADR 0032 — Impact evidence workflow with separate identification gate

Date: 2026-12-06. TH-024 engineering under ADR0019.

ALG0161.0.0 verifies the approved synthetic scalar difference-in-differences fixture
(52→48)−(51.5→52)=−4.5K. Missing period/control values return null; negative effects
and genuine numeric zeros are preserved. This arithmetic test cannot establish a
real intervention effect or uncertainty.

The public workflow reads an exact scoped target profile and optionally selected
published thermal before/after runs and a different mapped control component.
Native timestamps,100m support, Celsius observations, QA summaries, manifest hashes
and control WGS84 geometry remain attached. Before must precede after. Selecting
an object or timestamp never approves matching; forged approval fields are rejected.

No verified intervention dates, approved matched controls, reviewed comparability,
pre-trends/confounding/spillover evidence or adequate reviewed date-block series
exist. Therefore every real request returns NOT_EVALUATED, null impact in K and
null uncertainty bounds, explicit reasons/required sources and no job. No air or
comfort effect is inferred. Scalar fixture values never enter the real API path.
Future actual impact execution must use the existing durable job system and
actual reviewed inputs before publishing an outcome. Scientific release remains
denied by the source product policy. No renewed science investigation is needed
to implement these independent input and availability paths.
