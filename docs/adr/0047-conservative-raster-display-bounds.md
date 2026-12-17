# ADR 0047 — Conservative published LST display bounds

Date: 2026-12-12

Status: Trial rejected and reverted; no runtime optimization retained.

The raster investigation isolates substantial browser origin queues and API render-slot waits. The retained study requests 16 initial LST tiles per session; eight are outside the COG footprint. Storage transfers only a 7,652-byte COG on the sampled fresh-process read, publication SQL executes in 0.036 ms, and isolated authenticated requests are much faster than the concurrent browser path. Adding the rejected cache again is not justified.

Trial one change: supply optional conservative WGS84 display bounds from existing authorized published LST cell geometries, expanded by one 100 m cell before transformation. MapLibre can then omit tiles outside this envelope. The bounds are display metadata only. Existing COG preparation publishes fixed 100 m EPSG:32640 cells; all retained publications must be checked against the actual COG footprint before acceptance. Missing geometry returns null with a reason and retains the original unbounded source behavior. An outward margin protects the native pixel footprint and transformation edges; it does not change resolution or scientific support.

Keep every authorization/publication check, private S3 access, raster/QA values, NoData, palettes, dates, provenance, overlays and Concept B interaction. No COG, scientific algorithm, migration, infrastructure, resource limit, pool, timeout or cache change. Only API/web code and the additive API contract/types change. Measure any extra snapshot query cost as well as the reduction in tile requests.

Use a clean contemporary original-source nine-session production baseline and exactly one matched after benchmark, with the original hydration definition. Keep the trial only for meaningful overall improvement without unacceptable regressions. Otherwise restore only its exact source changes and deployment. Stop at R6; no TH-033, scientific continuation, commit or publication.

Outcome: nine clean contemporary baseline sessions versus nine trial sessions measured minimum 3572.560→3334.652 ms, median 4055.138→3663.529 ms, mean 4122.069→4113.457 ms and maximum 4860.146→5447.223 ms. Requests fell 144→81 with zero API/browser errors and passing correctness checks. The mean changed only 0.21% and the worst sample regressed 12.08%; all sessions missed 3 s. Reject the trial despite the lower median. Four source files and API/web deployment were restored to their original state; the trial-only test/diffs remain in artifacts. All104 protected original hashes match; nine services are healthy. Detailed evidence: docs/validation/RASTER_PIPELINE_2026-12-12.md. No second optimization, TH-033, science, commit or publication.
