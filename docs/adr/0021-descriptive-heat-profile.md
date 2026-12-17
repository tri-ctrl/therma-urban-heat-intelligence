# ADR 0021 — Descriptive profiles retain separate source dates and scientific gates

Date: 2026-12-05. TH-015 follows owner-authorized ADR0019 and completed contextADR0020.

Compose read-only existing approved-AOI hotspot component, published COG/vegetation
and context inputs. No new job or source calculation. URBAN_HEAT_PROFILE1.0.0 uses
exact fixed100m cells for area-weighted accepted means/ranges/QA support, component
persistence and historical class areas. Source dates remain separate; current2026
OSM and2021WorldCover do not become contemporaneous2023 scientific covariates.

Missing values/support stay null with reasons; canopy stays unavailable. Components
and nearby context share one accessible selection across questions. Full original
summaries/runIDs/manifestSHA256 and limitations accompany the result. Paired and
causal inference remain disabled. Shared backend policy denies restricted release;
engineering completion never provides review, independent validation or approval.

The existing context remains independently queryable and tested. Profile extraction
adds no migration, source replacement, ingestion, credentials or volume changes.
