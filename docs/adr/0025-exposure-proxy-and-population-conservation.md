# ADR 0025 — Facility indicators and conservative population-count software

Date: 2026-12-05. TH-017 research engineering under ADR0019; original A05 acceptance
requires facility counts, population conservation and explicit proxy labels.

Use the existing trusted project/AOI/component profile and its metric clipped
context to provide separate mapped schools, hospitals, bus stops and pedestrian
paths. Categories are not additive people counts. Completeness stays unknown,
2026 source vintage does not establish 2023 occupancy, and facilities outside the
retained AOI remain unavailable. Product lineage and release denial are inherited.

No licensed dated population count grid exists in the approved project. The API
therefore returns null residential population proxy, occupancy and person-hours
with separate reasons. It accepts no client-supplied population counts/approvals.
This missing execution input does not block independent facility/software work.

Implement a bounded pure areal-count allocator in the existing science package
and verify it only with explicitly SYNTHETIC fixtures. Require metric non-overlapping
positive-area grids, count semantics (reject density), source identity/date/licence/
native resolution and finite nonnegative counts. Allocate source count multiplied
by intersected-area/source-area. Account for allocated plus unallocated known
counts, preserving totals across resolution changes and partial AOIs. Unknown
source counts, absent coverage and partially covered targets remain null with
different reasons; preserve known partial contributions without claiming totals.
Arithmetic equality tolerance is numerical, not a scientific coverage threshold.

This code is not a real population result, approved data source, occupancy model,
person-hours estimate or personal heat-risk inference. Actual execution remains
behind the typed population-data gate and any applicable source/scientific review.
No import adapter, production population job or release approval is fabricated.
