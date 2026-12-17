# ADR 0002 — Scaffold paths and persistent state

Accepted 2026-12-03. Keep the executable scaffold layout and shared Compose graph
instead of duplicating the older architecture's proposed paths. Reconcile the
interrupted TH-001 before new work. Validate task dependencies, cycles, readiness,
completion evidence and blockers with standard-library tools, and append session
history through atomic file replacements. Task JSON is authoritative if an
interruption occurs between the two file replacements. Preserve the standalone
prototype and all unrelated user files, including `.idea`.

The four local domain skills are absent in this checkout and inspected ancestor
skill directories. The supplied scientific, API and UI specifications provide the
operative requirements. Record the missing files; do not fabricate skill content.
