# ADR 0043 — Canonical local frontend origin

Date: 2026-12-11. Status: accepted within the owner's production blank-page repair.

The reported `http://localhost:3001` navigation never received HTML in fresh native
Chrome. Host resolution returns `::1` before `127.0.0.1`. Zalo PID 99982 owns
`*:3001` on IPv6, whereas Docker owns `127.0.0.1:3001` on IPv4. Bounded socket
probes connect to both: IPv6 times out waiting for HTTP, IPv4 returns 200. This
is a host listener conflict before React or identity initialization, not a
frontend bundle, MIME, CSP, API or authentication defect.

Use and prominently document `http://127.0.0.1:3001/` on this host, matching the
existing Docker binding and configured identity issuer. No application code,
configuration, credentials or listener changes are necessary. Preserve the other
application; no service is rebuilt or restarted. TLS verification, authentication,
CSP, Concept B and scientific gates remain unchanged.

The running web image is exactly the image built for the preceding TH-032 Docker
browser acceptance: `sha256:89e4db13d6c49c60653ee13238be1b42a1eea479d9a132b25202a8b5ba51ec3c`.
Those tests used `BASE_URL=http://127.0.0.1:3001`, not the conflicting hostname or
Vite preview. Internal container health checks do not exercise host resolution.

Fresh browser verification at the canonical origin passed visible login, actual
sign-in, retained REAL project/AOI selection, Concept B and geographic MapLibre
rendering. No console errors, runtime exceptions, failed requests or HTTP errors.
See `docs/validation/TH-032-production-startup.md`. The hostname remains affected
by the unrelated IPv6 listener; the numeric origin is the verified working URL.
