# ADR 0018 — Acquisition-level comparability evidence without scientific promotion

Date: 2026-12-05. User authorization: investigate TH-012's scientific blocker,
retrieve accessible real evidence, implement missing evidence capabilities and
preserve every existing dataset. Scientific criteria and study scope are unchanged.

Use `COMPARABILITY_EVIDENCE_AUDIT 1.0.0` in the existing Python science package.
Capture the existing A02 manifest and ten small Landsat MTL/STAC originals through
read-only SQL and the existing private storage client. Verify original sizes and
SHA-256 before decoding. Keep native seven-digit scene-center times alongside
the already published microsecond timestamps; do not rewrite any source record.

Anonymous allowlisted, bounded public-provider requests retrieve NOAA NCEI ISD
station observations and supplementary NASA POWER background context. Persist
original responses, request URLs, timestamps, status, sizes and hashes in the local
evidence bundle. Retain failed/misleading responses too. HTTP 200 alone cannot
authorize ingestion: two NOAA CSV routes returned HTML; the actual JSON service
and gzip archive worked. Units, provider QC, missing sentinels, source spatial
support and duplicate station report types remain explicit. Do not interpolate,
assume station instrument heights, derive RH, aggregate an invented antecedent
window or attach coarse weather values to individual 100 m thermal cells.

This is a local scientific audit artifact, not an approved weather analysis or a
new production job/publication type. It uses no schema migration, direct Python
database write, new UI or scientific-run replacement. New production ingestion
or publication must use the established Java-owned scoped job and verification
boundary once a scientifically approved source/time/QA policy exists. The current
version intentionally cannot accept a caller-supplied approval and promote a run.
Raw responses and full-day normalized observations remain in `.artifacts`; the
versioned machine-readable report is in `docs/validation` and replays offline.

The roadmap requires five **comparable** real scenes. A02 explicitly permits the
labelled urban-relative median alternative; lack of a genuine nonurban matched
reference does not invalidate that numerical alternative. Genuine matched-reference
use still needs separate scientific approval under ADR 0015. Neither authority
defines quantitative weather-matching tolerances, accepted station representativeness,
an antecedent window or a rule declaring these five dates comparable. Data
availability cannot supply those decisions. Qualified scientific review of those
rules and the acquisition evidence remains required by the persisted gate.

The roadmap does not expressly require an independent external reviewer or completed
independent LST validation as a TH-012 completion condition. Independent scientific
validation is a separate operational-publication/release requirement, with later
TH-025 work. Do not turn a missing weather policy into an invented external agency
approval requirement, or call source-byte reproduction independent validation.

ERA5-Land and ERA5 anonymous retrieval probes returned HTTP 401. Their account and
manual licence-acceptance requirements were verified against official CDS pages.
No credential was inspected, created, exposed or changed; no terms were accepted
on the owner's behalf. NCM's public site was accessible, but no historical station
series or redistribution permission was obtained directly from NCM. NOAA-hosted
airport observations do not imply NCM approval or complete local station coverage.

TH-012 remains BLOCKED, review PENDING, independent validation NOT_PERFORMED,
comparability PARTIAL and operationalUse false. TH-014 remains pending and ineligible.
See the scientific-blocker and comparability-evidence reports for actual evidence,
tests and the specific next scientific decision. No roadmap acceptance was changed.
