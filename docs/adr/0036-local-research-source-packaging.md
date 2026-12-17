# ADR 0036 — Deterministic local research source package

Date: 2026-12-06. TH-028 engineering under ADR0019.

Use the shared Compose/Makefile baseline, exact dependency locks and preserved
additive migrations. A local source bundle normalizes archive timestamps/ownership
and file modes, records exact source hashes and scientific gates, and excludes
private environment/key material, runtime datasets/volumes and build/test outputs.
Bounded streaming verification rejects unsafe members and mismatched/missing files.
No source bytes, credentials, approvals, checksum or Docker volume is rewritten.

Test reproducibility with two identical source builds and verify a clean installation
from the extracted verified bundle in a fresh unique Compose project. This confirms
local engineering installation, not real data availability, scientific acceptance,
independent validation, external deployment or redistribution authorization. Final
administrative evidence can update the local snapshot after installation testing;
runtime source hashes must remain identical to the tested candidate. Retain every
test volume. The release guide prominently documents all unresolved scientific and
local capacity limits. Publication remains a separate owner authorization gate.
