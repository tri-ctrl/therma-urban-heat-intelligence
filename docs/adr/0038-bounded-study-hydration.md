# ADR 0038 — Bound study hydration and reuse authorized descriptive evidence

Date: 2026-12-06. TH-030 research engineering.

Preserve four DB connections and current timeouts. Eliminate eager duplicated
profile/context work with one authorized inventory and one common-analysis boundary;
lazy mount inactive panels. Bound page GET concurrency to4/queue64, deduplicate only
identical authorized requests and abort obsolete work. Reuse one in-memory result
for30seconds with exact subject/project/AOI/source/component/buffer/version identity;
no cross-user backend cache or credential persistence.

Read-only repeatable transactions cover only bounded DB operations and existing
pure descriptive summary functions. External tile rendering remains outside DB
transactions. Browser measurement distinguishes sign-in shell, inventory/map,
selected profile and completed tiles. Three API-cold rounds/nine sessions succeeded
with no failed API responses, complete hydration5.615–6.394s locally. This does not
establish a3second full-load target, production capacity or scientific acceptance.
See validation/TH-030.md for commands, raw samples and preserved earlier failure.
