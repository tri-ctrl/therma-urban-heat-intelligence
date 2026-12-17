# ADR 0046 — Bounded immutable COG byte-range reuse

Date: 2026-12-12

Status: Trial rejected and reverted after one owner-authorized local performance iteration. Measured outcome is recorded in `docs/validation/TARGETED_PERFORMANCE_2026-12-12.md`.

The unchanged nine-session API-cold production baseline measured full selected-tile hydration at 3603.776–6099.661 ms, median 4869.879 ms, with zero API errors. Raster requests had median browser duration 1863.23 ms, browser queue 991.27 ms and server wait 1031.99 ms. Raster traffic also queued vector and selected-profile requests. There were no duplicate API requests.

Trial GDAL's process byte-range cache at 16 MiB in the existing tile environment, replacing its zero-byte bound. Each tile opens an immutable COG at its existing bucket/project/content-hash path, making reuse of shared headers and ranges a plausible optimization. The intended benefit is fewer repeated private object reads without caching authorization decisions or public HTTP responses. Server wait may also include database, render and capacity contention; the baseline does not isolate those costs.

Retain service identity and database publication checks before each COG open, API project authorization, `Cache-Control: no-store`, fixed palettes, nearest display, null masks, native resolution, provenance, request bounds and existing concurrency/timeouts. No scientific algorithm, dependency, persistent configuration, credential, migration, dataset or volume changes. The change applies to the shared LST/vegetation environment and needs only the tile-server image rebuilt.

Keep the existing benchmark definition, API-cold restarts, three concurrent fresh sessions per round and all hydration assertions. Run existing tile/privacy/source-value regressions and one matched nine-session post benchmark. Report the outcome even if the three-second target remains unmet; do not continue optimizing automatically. No TH-033, scientific acceptance, archive replacement, commit or publication.

Outcome: all regressions and both nine-session browser runs passed with zero API errors, but the trial did not demonstrate an overall improvement. Full-hydration median fell from 4869.879 to 4561.143 ms (6.3397%), while mean rose from 4817.159 to 5122.634 ms (6.3414%) and maximum rose from 6099.661 to 6465.478 ms (5.9973%). Raster median duration rose from 1863.232 to 2316.678 ms. Every session missed the three-second target. These small variable local samples do not isolate causality.

Restore the exact original tile-service bytes and rebuild only that runtime service. Preserve all trial evidence and reuse the passing baseline for the restored original source. No further optimization or benchmark iteration. The next recommended performance work is to profile raster database, private object-read, render and queue costs separately before selecting another bounded change.
