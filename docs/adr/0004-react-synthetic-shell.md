# ADR 0004 — React shell with isolated synthetic workspace

Accepted 2026-12-03. Replace the copied HTML in `apps/web` with React/TypeScript
components built by Vite. Preserve `prototype/index.html` as an immutable visual
and interaction reference. Use the approved forest/sage palette, white cards,
responsive map/insight split and six question buttons. Self-host Inter and IBM
Plex Mono font assets so the shell needs no external fonts or basemap requests.

Retain the supplied prototype's illustrative area fixtures, explicitly labelled
SYNTHETIC. Store only validated synthetic selection/preferences under
`therma:synthetic:workspace:v1`. Reject malformed and real-mode records under
that key. Real project IDs and data must use a separate store in TH-004.
Synthetic mode remains visible in the sticky header and evidence. Simple/Expert
changes explanation depth, never scientific values. Do not create fake acquisition
years or interpolate observations. Missing real data, comfort, scenario outputs,
priorities and intervention impact remain unavailable. Test fixture values are
not processed observations or scientific validation.

Use native controls for selection and a native modal dialog for evidence,
including focus containment, Escape and focus restoration. Provide components
for loading/empty/error/partial states without inventing a live feed. A schematic
map remains until MapLibre/AOI work in TH-004. This decision does not complete
data ingestion, AOI CRUD, scientific algorithms or the later evidence engine.

Nginx serves the built assets and proxies same-origin `/api/` routes to the control
plane, `/tiles/` to the tile service, and `/api/health/readiness` to Actuator.
Docker DNS resolves upstreams dynamically so web can start independently. The
tile service still exposes readiness only; TH-010 must enforce project-scoped
authorization before serving actual tiles. No arbitrary external URL is accepted.
Security headers limit assets/connections to this origin. No external publication.

Versions come from the official npm registry and the npm lockfile. Build and test
stages use a verified official native ARM64 Node 24 digest; only compiled static
assets enter the nginx runtime. Browser acceptance runs against actual nginx at
1440, 1024 and 390 px, including keyboard focus, WCAG automated checks and reduced
motion. Automated checks do not establish complete WCAG conformance.
