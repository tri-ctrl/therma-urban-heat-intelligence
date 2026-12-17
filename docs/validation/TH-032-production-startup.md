# TH-032 production startup incident — 2026-12-11

Resolved access through **http://127.0.0.1:3001/**. The reported hostname is blocked
by an unrelated host IPv6 listener. No product code defect was reproduced.
Accepted TH-032 engineering status and all scientific gates remain unchanged.
Evidence: `.artifacts/TH-032/production-blank-page/`. ADR 0043.

## Exact cause and browser observations

Fresh native Google Chrome, headless, 1440 × 1000, against the existing Docker app:

- `http://localhost:3001/`: navigation times out after 25 seconds, no HTTP response,
  no document/root, no JavaScript execution or console/runtime errors. This is a
  pending document request, not a failed JavaScript asset. The browser remains blank;
  a screenshot of that unsettled navigation also times out. `before.json` records it.
- `http://127.0.0.1:3001/`: renders the actual login UI. Actual planner sign-in,
  existing `Al Reem Island approved study · REAL` project and retained AOI selection
  succeed. Concept B and geographic MapLibre render; map idle/ready are true.
  Center `[54.408685200000036, 24.49250387157015]`, zoom 13.158446389234365.
- Final targeted verification: 64 responses, including 26 API and 20 tile responses;
  zero HTTP errors, console warnings/errors, runtime exceptions or failed requests.
  No source acquisition, processing, proposal write or export was executed.

`localhost` resolves to IPv6 `::1` first, then IPv4 `127.0.0.1`. Listener inspection
shows Zalo PID 99982 on IPv6 `*:3001`, Docker PID 6518 on IPv4 `127.0.0.1:3001`.
Independent bounded TCP/HTTP probes connect successfully to both addresses; IPv6
times out without HTTP bytes, IPv4 returns `HTTP/1.1 200 OK` even with a
`Host: localhost:3001` header. Host routing, rather than the HTTP Host header,
accounts for the difference. No unrelated process or host configuration changed.

## Production assets and initialization

The existing Docker web image is
`sha256:89e4db13d6c49c60653ee13238be1b42a1eea479d9a132b25202a8b5ba51ec3c`,
container `b451899ecf17d655ce1c45ff325e8f0560110edb13569dea5cd2660efcad1d32`.

| Deployed asset | Status | MIME | Bytes |
|---|---|---|---|
| `/index.html` (also `/`) | 200 | text/html | 546 |
| `/assets/index-Berr7Ol_.js` | 200 | application/javascript | 236654 |
| `/assets/index-CqAVbKcG.css` | 200 | text/css | 10219 |
| `/assets/ProjectWorkspace-CSA8wb9I.js` | 200 | application/javascript | 1125231 |
| `/assets/ProjectWorkspace-CQiwpLj0.css` | 200 | text/css | 86057 |

HTML references the correct root-relative asset paths. Lazy workspace JS/CSS and
fonts load successfully. `asset-comparison.json` retains deployed hashes; local
host `dist` is a separate build output and was not substituted for deployed assets.
The deployed Nginx configuration hash equals the checked-out configuration:
`ee982eec2a9d8c47834478170abf4b1c6b5d23eeb5f9e915bc6a338639481c93`.
The existing CSP remains intact, including `script-src 'self'`, same-origin
connections and `worker-src 'self' blob:`. No CSP violation was observed.

Reviewed only required operating/product references, frontend entry/root,
Dockerfile, Nginx/Vite/runtime configuration, identity/project initialization and
relevant acceptance evidence/helpers. React renders before asynchronous check-sso;
actual sign-in/API/map verification confirms initialization works at the canonical
origin. No framework, security or authentication modification was warranted.

## Why green checks did not cover the owner URL

Compose web health uses `wget -q -O /dev/null http://127.0.0.1/` **inside** the
container, port 80. It verifies Nginx can return HTML without testing host listeners,
DNS, published IPv6 ports or browser execution. All nine services can remain healthy
while the owner connects to a different application on the host.

The previous TH-032 browser acceptance ran against actual Docker/Nginx with
`BASE_URL=http://127.0.0.1:3001` and native Chrome. The image digest above exactly
matches `concept-b-final/web-legends-retry.log`. Its successful behavior is reproduced
here. That acceptance did not test the `localhost` IPv6 alias; this was not a Vite
preview versus Docker discrepancy.

## Exact commands and results

From the repository root:

```sh
docker compose ps
curl --max-time 10 -sS -D - http://127.0.0.1:3001/
curl --max-time 10 -sS -D - http://localhost:3001/
curl -4 --noproxy '*' --max-time 5 -sS -D - http://localhost:3001/
curl -6 --noproxy '*' --max-time 5 -sS -D - http://localhost:3001/
lsof -nP -iTCP:3001 -sTCP:LISTEN
docker inspect therma-web-1 --format '{{.Id}} {{.Image}} {{json .NetworkSettings.Ports}} {{json .Mounts}}'
docker compose exec -T web sh -c 'ls -lh /usr/share/nginx/html/assets; cat /usr/share/nginx/html/index.html; sha256sum /etc/nginx/conf.d/default.conf'
node .artifacts/TH-032/production-blank-page/reproduce.cjs
node .artifacts/TH-032/production-blank-page/verify.cjs
```

Results: all nine runtime services healthy; numeric/forced IPv4 HTTP 200; default
hostname/forced IPv6 curl exit 28 (timeout). Listener inspection identifies both
owners. Fresh Chrome reproduction distinguishes the origins; targeted production
verification PASS (all seven checks). `root-cause.json` also records independent
Python socket probes, resolution, exact listener output and protected config hashes.
`verification.json` retains sanitized response URLs/status/MIME/CSP and browser
errors; no tokens, authorization headers or credential-bearing trace are saved.

Actual production screenshots, visually inspected:

- `.artifacts/TH-032/production-blank-page/production-login.png`
- `.artifacts/TH-032/production-blank-page/production-workspace.png`

## Minimal correction and preservation

README and Docker startup guidance now prominently specify the canonical numeric
URL and targeted host-listener diagnostics. No application source/configuration,
credentials, database/migration, source data, volume, proposal or release bundle was
modified. No service rebuild/restart, full regression, commit or publication.
The existing runtime remains running. Documentation/state checks and final runtime
preservation results are recorded in the incident artifact directory.

`python3 -O scripts/check_status.py`: PASS (31 completed, one scientifically
blocked, no pending/in-progress tasks). `git diff --check`: PASS.
`final-checks.json` confirms unchanged private `.env`, Compose, web Dockerfile and
Nginx hashes, unchanged web container/image/binding, and all nine services healthy.

Remaining condition: `localhost:3001` still reaches the unrelated IPv6 listener;
resolving that alias requires host/application changes outside this repair. There
is no blocker to the verified application at `http://127.0.0.1:3001/`.
