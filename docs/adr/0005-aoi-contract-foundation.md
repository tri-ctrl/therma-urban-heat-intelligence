# ADR 0005 — Project/AOI contract foundation (TH-004 in progress)

Accepted 2026-12-03 for interface preparation; server behavior remains pending.
`packages/contracts/openapi.json` is the authored schema source. Mark all planned
operations explicitly; generated TypeScript types are not evidence of running
endpoints. Use the canonical `/api/v1` base and project-scoped paths.

An AOI update creates an immutable version through the canonical POST route.
An optional predecessor version enables optimistic concurrency; stale versions
return 409. DELETE archives the AOI and preserves its geometry versions. These
are proposed CRUD contract details to implement and test in the remaining slice.
Project membership and write roles must be enforced server-side; a typed client
does not provide authorization. OIDC issuer/audience and identity integration
are not yet configured.

Geometry is strictly WGS84 longitude/latitude Polygon or MultiPolygon at the API
boundary. Bound coordinate counts and numeric ranges. The future PostGIS layer
must reject invalid topology, open rings and unsupported area/resource limits.
Do not claim schema validation checks topology. Projection for metric calculations
remains UTM 40N for Abu Dhabi, configurable as specified.

Scientific findings distinguish provenance from review status. A missing value
requires null and a nonempty missing reason; zero and negative values remain valid.
The OpenAPI finding model is preparatory and produces no scientific output.
The client obtains tokens from a callback, sends them only to the same-origin API,
disables HTTP caching/redirects and never stores tokens in browser storage.

The current openapi-typescript 7.13.0 declares a TypeScript 5.x peer requirement,
while the tested frontend uses TypeScript 7.0.2. Keep code generation in its own
locked tool package using TypeScript 5.9.3; do not force incompatible peer versions
or downgrade the tested frontend. Generated declarations are checked by the
frontend compiler. Runtime project persistence, authentication and MapLibre
integration remain the TH-004 completion gates.
