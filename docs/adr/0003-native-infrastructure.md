# ADR 0003 — Native ARM64 infrastructure and truthful readiness

Accepted 2026-12-03. The supplied `postgis/postgis:16-3.5` index exposes AMD64
only. Build natively from digest-pinned PostgreSQL 16 Bookworm and install pinned
PGDG PostGIS packages (`3.7.0+dfsg-2.pgdg12+1`, available for ARM64 at inspection).
The proposed PostGIS 3.5 baseline is updated to the packaged version, without
producing scientific results. Preserve existing data volumes. Bootstrap PostGIS
only for new databases; an existing database missing the extension must fail
readiness and be reviewed before modification. Capture platform manifests in
`docs/image-manifests.json` and runtime versions in task evidence.

Python services share a bounded dependency probe module. Liveness and dependency
readiness are separate; `functional_ready` stays false for the worker, science
API and tile placeholder. Spring Boot 3.5.16 readiness checks real JDBC and Redis
connections. No background job consumption or raster functionality is implied.
Initialize the private S3 bucket using authenticated requests, fail on permission
errors, and test signed PUT/GET/DELETE plus unsigned/tampered request rejection.
Keep filer metadata and object volumes under `/data`. Disable recursive deletion
of nonempty buckets.

The first real write test exposed upstream growth of seven volumes against the
original four-volume cap. Configure one-volume growth and raise the cap to 16
to retain the four already allocated volumes without deletion while allowing
the authenticated bucket's collection to allocate its own volume. Volumes have
a 256 MiB size limit and are allocated on demand. Bucket initialization now
verifies actual write/read bytes and removes only its unique probe object.

The observed Docker daemon has 13.78 GiB RAM, below the proposed 22–24 GiB.
Reduce scaffold service limits (including worker 2 GiB) and keep scientific
compute disabled until measured processing requirements are known. Do not change
Docker Desktop settings or remove other projects' resources.

This network uses a host-trusted Cloudflare Gateway CA absent from stock builder
images. Support an optional `THERMA_BUILD_CA_FILE` through a BuildKit secret.
Import it into the Java builder truststore and use it in the pip build CA bundle;
retain TLS validation and default trust roots. No certificate private key or
credential is used. Do not commit machine trust material. No CA is required on
networks using public certificate chains. A verified, already cached official
Python 3.12 ARM64 digest replaces the Bookworm candidate after repeated truncated
layer downloads; no emulation or unverified mirror is used.

Integration uses a unique `therma-it-*` Compose project, no published ports, its
own network and test-only named volumes. Fault injection and fixture cleanup run
only there. Test data are ephemeral in purpose; every volume is retained even on
failure to honor the user's prohibition on volume deletion. Runtime containers
are stopped after testing. Existing user datasets are never removed.
