> Historical saved state from the earlier execution window. The resumed implementation and actual results are recorded in [TH-004.md](TH-004.md).

# TH-004 progress — incomplete

This is a tested contract/transport foundation, not completed AOI management.
No running project/AOI domain endpoints, OIDC verification, database migrations
or MapLibre geometry controls have been implemented. TH-004 stays `in_progress`.

Completed changes: authored planned OpenAPI 3.1 project/AOI paths and shared
scientific types, generated TypeScript declarations, exact-version generator
package/lockfile, same-origin authenticated transport, compile-time regression
cases for null/missing reasons, negative values, validation taxonomy, coordinate
dimensions and explicit project data mode. Client tokens come from memory;
requests disable caching and redirects. Tests use explicit mocks and synthetic
tokens, not a functioning authenticated server.

Actual checks:

- `npm install --no-audit --no-fund` in `packages/contracts`: passed with exact
  openapi-typescript 7.13.0 and TypeScript 5.9.3. The first attempt to install
  the generator in the frontend failed its TypeScript 5.x peer requirement;
  isolated generator tooling fixed compatibility without forced dependencies.
- `npm --prefix packages/contracts run generate`: passed.
- `npm --prefix packages/contracts run check`: passed; declarations current.
- `npm run build && npm test` in `apps/web`: TypeScript/Vite build passed;
  10 tests passed (7 shell/state cases, 3 transport authentication/security cases).
- `docker compose build web web-test`: passed with compile-time contract checks
  and 10 Vitest tests. `docker compose up -d --wait web`: healthy.
- Existing TH-003 9/9 browser acceptance remains valid: no production UI path
  imports the preparatory client yet. The final runtime static assets are
  unchanged by contract-only code. No browser result is claimed for AOI CRUD.
- `git diff --check` and `python3 scripts/check_status.py`: passed.

Resume TH-004 by implementing Java-owned project/AOI persistence and migrations,
local OIDC issuer/audience verification, project membership and role enforcement,
real PostGIS geometry validation and version/archive behavior. Add API integration
tests for unauthorized and cross-project requests, invalid/self-intersecting
geometry, version conflicts and CRUD. Then integrate MapLibre, keyboard geometry
alternatives and selected AOI state separately from synthetic fixture preferences.
Generate the contract from the implemented API or reconcile it against the
authored schema, and add server/client contract tests. Build affected services,
run isolated integration and browser tests, and pass every TH-004 acceptance gate
before completion. No human blocker has been identified; remaining work requires
another execution window.
