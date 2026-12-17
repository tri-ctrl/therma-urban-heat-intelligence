# ADR 0030 — Footprint and assumed cost comparison

Date: 2026-12-06. TH-022 engineering under ADR0019.

Compare each immutable proposal to its retained mapped object baseline. Report
projected EPSG32640 polygon areas, intersection, unary union and proposal difference;
these are footprint metrics, never shade or thermal benefit. Point/line baselines
have zero polygon area by definition, with dimension explicit. Existing original
geometry, proposal WGS84 coordinates, source provenance and dates are retained.

Optional quantity/unit-price/unit fields extend the versioned JSON definition
without rewriting earlier versions or adding a migration. A complete cost requires
quantity, nonnegative unit price in AED, unit(m2/m/item), ISO date and explicit
source. Cost is quantity × unit price, decimal half-up rounded to0.01AED. All inputs
are USER_ASSUMED; no quotes, lifecycle costs or feasibility are inferred. Unknown
mandatory fields produce null plus all missing reasons. The earlier separately
entered total is retained, but cannot substitute for missing unit-cost evidence.
Zero is permitted only as an explicit entered cost assumption.

The read-only comparison API reuses scenario membership, immutable evidence and
backend release policy. The frontend requests a saved version explicitly; edits
invalidate the displayed comparison. Real shade benefit and temperature reduction
remain null with reasons. Suitable geometry/heights/paired forcing and calibration
are not supplied by these controls. No benefit summation, ROI or scientific release
is enabled. Test geometry/cost fixtures are explicitly synthetic software checks.
