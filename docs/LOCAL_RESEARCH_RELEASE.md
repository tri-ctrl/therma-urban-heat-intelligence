# Local research installation and package verification

This is a local research source snapshot, not a scientific/operational release.
TH012 comparability/review remain unapproved; independent validation NOT_PERFORMED.
No external deployment or publication is authorized. See ROADMAP_DEPENDENCIES.md,
RESEARCH_DEMO.md and the task validation reports for actual engineering acceptance.

The protected 2.0 archive is `.artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz`,
SHA256 `bca183b86c43a97a85cf5a3c89a5f1c609c79fb7a560e9e5f93cf3228c1d50c3`.
Run `make verify-research-package` to verify it. The builder refuses to overwrite
that existing baseline. After GIS acceptance, run `make gis-research-package` and
`make verify-gis-research-package` for the separate versioned
`.artifacts/release/therma-3.0.0-gis-LOCAL-RESEARCH-ONLY.tar.gz`. The deterministic
gzip/tar bundle contains an exact per-file size/SHA256 manifest, source, locked
dependencies, migrations, development fixtures, scientific limitations and docs.
Private .env/cert/key material, real datasets, Docker volumes, build caches and test
outputs are excluded. Existing private storage is not copied or modified. Retained
scientific metadata/provenance documents are included; no redistribution permission
is granted. Never upload the package externally without authorization.

Verify before extraction with `python3 scripts/package_research.py --verify PATH`.
Only regular relative source members matching the manifest are permitted; traversal,
symlinks, private environment, duplicate/unknown/missing members and hash/size errors
fail. Extract into a new empty directory, retaining the supplied manifest.
Integrity hashes do not establish authorship; compare the archive SHA256 with the
trusted local build evidence. This is deterministic source packaging. Future binary
rebuild identity depends on availability of pinned base images and upstream OS
packages; the dated local runtime image inventory records the tested installation.

For a new local installation, read DOCKER_DEVELOPMENT.md and .env.example, create
a new ignored .env with local database/application credentials and available loopback
ports, then use the existing Compose/Makefile baseline. Never replace an existing
.env, database, identity store or volume. `make config`, `make up`, `make smoke`,
`make check` and relevant tests reproduce local acceptance. Native ARM64 is tested;
other platforms must be tested separately. Do not disable TLS verification.

`make integration` uses a unique isolated Compose project with no host ports. It
installs the source on fresh databases, verifies V1–V11 and project roles, uploads,
privacy, durable job recovery, dependency outages and retained DB/object bytes, then
stops containers with every volume retained. Fresh installs contain no real study
data; unavailable research outputs remain unavailable. Do not run the opt-in real
acquisition/processing tests to manufacture a demonstration or validation result.

Real execution gaps: licensed population counts and reviewed exposure normalization;
site feasibility ratings; suitable reviewed DSM/heights/optical/paired forcing;
documented intervention/control series, pre-trends/confounding review; independent
time/footprint references and actual release approvals. User geometry/cost/water
assumptions do not satisfy these requirements. Surface LST is not air temperature
or UTCI. No calibrated cooling, authoritative ranking or real impact is supplied.

ADR0034 retained the original cold parallel pool-contention failure. TH-030 replaces
eager duplicate reads with one authorized snapshot, lazy panels, cancellation and
bounded request concurrency, retaining four DB connections and existing timeouts.
Repeated three-session API-cold acceptance and individual shell/profile/tile timings
are recorded in the GIS evidence. These bounded local results provide no production
capacity guarantee. Fresh installs contain no real observations, proposals or tiles.


THERMA 3.0 GIS acceptance and local verification are recorded in
`validation/TH-032-final-gis.md`; actual captures are indexed in
`validation/TH-032-SCREENSHOTS.md`. The checksum sidecar is
`.artifacts/release/therma-3.0.0-gis-LOCAL-RESEARCH-ONLY.tar.gz.sha256`.
Acceptance artifacts, browser traces and downloaded files remain in the local
workspace outside the bundle. Do not infer scientific or institutional production
readiness from the source package or its engineering acceptance.

The tracked SeaweedFS S3 JSON and Keycloak realm are public local development
fixtures. They intentionally contain development identities consistent with Compose;
private ignored database/application credentials and trusted CA material are excluded.
Create a new private .env from .env.example only in a new installation directory,
supply local passwords, and preserve existing installations. A fresh installation
has no published real observations; the retained local datasets are not bundled.

Cold acceptance is API-cold: API restarts and fresh browser contexts retain database
and tile caches. Nine sessions pass with zero API errors; full hydration including
tiles3.891–6.266s, sign-in shell0.994–1.487s. Complete hydration does not meet the
original3s target. Warm sequential medians: snapshot57.49ms, common profile59.34ms,
context24.99ms, cached raster64.46ms. Four DB connections/timeouts unchanged. These
shared-workstation measurements are not a production capacity guarantee.

Corrected3.0candidate integrity/exclusions, deterministic reproduction, fresh extracted
configuration and current extracted web build passed. The unchanged backend/schema
uses retained clean V1–V11 installation evidence; a new full-stack installation is
not claimed. Completed source snapshot and final checksum are verified in the
final package logs under .artifacts/TH-032/concept-b-final. Prototype browser trace
ZIPs are excluded even when archived under docs/design; original files stay retained.
