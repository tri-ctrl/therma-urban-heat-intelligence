# ADR 0006 — Local OIDC and project-scoped boundaries

Accepted 2026-12-03 for TH-004. Java owns the `control` schema through Flyway.
Existing infrastructure data and synthetic UI fixtures remain intact.

Use the pinned, native ARM64 Keycloak development image as the local OIDC issuer.
The browser uses authorization code with S256 PKCE through the same-origin
`/identity` proxy; access/refresh tokens remain in Keycloak JS memory. Only
project/AOI identifiers and the PKCE flow state may use session storage. No
client secret is shipped to the browser. The Java resource server verifies RS256
signature, issuer, audience `therma-api`, expiry and subject. It obtains JWKS over
the private Compose network. Successful and failed API responses disable caching;
JSON bodies are bounded to 1 MiB. Health probes remain anonymous.

Local realm users `planner`, `outsider`, `reviewer` have passwords
`local-<username>-only`. These are explicit development fixtures. The integration
client permits direct grants solely for local automated tests; the browser client
requires PKCE. No sponsor identity, government credential or federation is assumed.
Fresh realms accept loopback ports 3000 and 3001. Different development ports
require updating explicit redirect allowlists. The realm volume preserves user
subjects; startup imports intentionally do not overwrite an existing realm.

All reads check project membership; nonmembership returns 404. Mutations require
both a planner/analyst/admin identity role and a writable project role. Creating
a project grants its creator project admin. Project admins may assign membership
to known issuer subjects via the scoped member endpoint; self-role changes are
rejected. Realm admin does not bypass project membership. Project/AOI mutations
append audit records. Production federation, TLS and identity administration remain
release concerns; this Compose configuration is loopback local development only.

AOI POST creates an immutable version. A predecessor ID selects the AOI being
edited; a stale predecessor or archived AOI returns 409. Project-row locking makes
competing updates serialize, preserving exactly one successor per current version.
DELETE archives the AOI and retains every version and audit record. Lists use
UUID cursors, stable ordering and a maximum page size of 100.

Boundary input is WGS84 Polygon/MultiPolygon with closed two-dimensional rings,
maximum 10,000 positions in total, 100 rings per polygon and 100 polygons.
Antimeridian crossings are rejected. PostGIS checks topology, holes, overlaps,
nonempty area and a configurable 2,500 km² projected area bound. Default metric
CRS is UTM 40N for the Abu Dhabi pilot; this is an input constraint, not a pilot
boundary approval or a scientific finding. Geometry is never silently repaired.

The independent project workspace uses MapLibre without external basemap requests.
Map click selection/drawing has an AOI select and longitude/latitude/GeoJSON
editor alternative. Boundary edits explicitly save a new version. REAL projects
show unavailable observations rather than synthetic metrics; SYNTHETIC projects
remain labelled. The approved synthetic shell remains a separate view with its
own preferences. Selection persists across questions and reload for each issuer
subject and project. Geometry validity is never labelled scientific validation.

Reference implementations consulted: [Spring Security JWT resource server](https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html),
[Keycloak container/realm import](https://www.keycloak.org/server/containers),
[MapLibre CSP requirements](https://github.com/maplibre/maplibre-gl-js/blob/main/docs/index.md).
