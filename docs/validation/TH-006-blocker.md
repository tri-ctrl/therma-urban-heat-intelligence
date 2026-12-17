# TH-006 — Real Landsat acquisition requires approved AOI context

Latest update, 2026-12-04: authorized local database provisioning is complete and
fully tested. A sourced Al Reem Island proposal now exists; the remaining gate is
explicit scientific approval of its exact boundary and study window. Review
[the proposal and map](../study-areas/al-reem-proposal-v1/README.md) and
[database/AOI evidence](DATABASE-AOI-2026-12-04.md). The 8.930274500 km²,
three-component WGS84 boundary from OSM relation 4249069 is persisted in
`therma.aoi_proposal` with PENDING review, separate from active `control.aoi`.
Actual active REAL AOI count remains 0. No synthetic boundary was promoted;
TH-006 and TH-007 remain blocked. The earlier inspection notes below are retained
as historical evidence, not a statement that no proposed boundary is available.

Status: blocked at target selection. No real discovery/download, scientific output
or validated scene manifest is claimed. TH-001 through TH-005 and TH-008 are
completed. TH-007 shares this approval gate; no dependency-ready task remains.

The saved session baseline explicitly says the Al Reem/central Abu Dhabi/Khalifa
City pilot AOI boundaries are pending. `docs/04-data.md` requires choosing an AOI
and acquisition window before the first small real Landsat L2SP ingestion.
AGENTS.md requires: "Stop for credentials, spending, external publication,
destructive operations or unresolved scientific approval."

The implemented project/AOI database currently contains only SYNTHETIC projects
and generated test boundaries. Reproduction after TH-005:

```sh
docker compose exec -T postgres psql -U therma -d therma -tAc "SELECT count(*) AS active_real_aois FROM control.aoi a JOIN control.project p ON p.id=a.project_id WHERE p.data_mode='REAL' AND NOT a.archived"
```

Actual result: `0`. The earlier grouped query likewise returned only SYNTHETIC
projects. None is an approved real pilot perimeter. The successful custom-upload
fixtures and their real stored bytes are explicitly synthetic acceptance inputs;
they do not satisfy TH-006's authorized real UAE L2SP scene/manifest criterion.

Requested missing context through the user-input tool while TH-005 verification
continued: an approved real project/AOI identifier or approved WGS84 boundary, and
any approved source/access reference. No answer has arrived at this checkpoint.
No provider credential failure was reproduced, no secret was requested in chat,
and no assumption is made that public Landsat requires paid access. The current
block is missing scientific target approval, not a fabricated credential outage.

Resume after that context arrives:

1. Reconcile blocked TH-006 with the supplied approved geometry and REAL project
   membership. Preserve synthetic namespace separation; retain/version the approved
   boundary rather than repurposing a test fixture.
2. Read only relevant Landsat adapter/provider references and docs/03-science.md
   A01 / docs/04-data.md acquisition details. Check actual authorized provider terms
   and access without printing credentials or persisting signed URLs.
3. Implement/test discover/fetch/normalize with allowlisted provider URLs, bounded
   streaming, retry/rate limits, immutable original bytes and SHA-256 manifests.
4. Discover one actual intersecting summer 2023–2026 L2SP scene and fetch ST_B10,
   QA_PIXEL, QA_RADSAT, ST_QA, ST_CDIST and metadata as authorized. Preserve native
   thermal support (~100 m), delivery grid (30 m), QA, timestamps and lineage.
5. Verify the real manifest and all required tests/build/start gates before claiming
   TH-006 complete. Temperature processing belongs to TH-009.

No TH-006 source changes/images/tests were fabricated. The local stack remains
healthy. TH-008 subsequently completed; TH-007 requires the same approved AOI.
The explicit unresolved-scientific-approval rule applies to real acquisition.

## 2026-12-04 resumption check

Reconciled the working tree and persistent state without reopening completed
tasks or resetting existing implementation. No task is interrupted. The required
local `.agents/skills` directory and searched ancestor directories are absent;
the four domain skills named in SKILLS.md were not available to read.

The acquisition prerequisite remains missing. Re-ran the active REAL AOI query
above: `0`. Also ran:

```sh
docker compose exec -T postgres psql -U therma -d therma -tAc "SELECT data_mode, count(*) FROM control.project GROUP BY data_mode ORDER BY data_mode"
```

Actual result at this checkpoint: `SYNTHETIC|77`; no REAL project or approved
acquisition boundary was found. No provider request or download was attempted.

Actual verification during this resumption:

```sh
make check
make smoke
npm --prefix packages/contracts run check
npm --prefix apps/web run build
npm --prefix apps/web test
git diff --check
git diff --exit-code -- prototype/index.html infrastructure/seaweedfs/s3.json
```

All passed: 6 repository tests and Compose/state validation; HTTP/dependency
readiness and signed S3 PUT/GET/DELETE with unsigned/tampered rejection; generated
contract freshness; TypeScript/Vite production build; 16 frontend tests. Vite
reported its existing large-chunk warning. Docker reported native `aarch64`,
with all nine runtime services healthy and storage initialization exited 0.
These checks verify existing implementation, not TH-006/TH-007 acceptance.
Browser and full isolated integration suites were not rerun at this checkpoint.

Stop with 6 completed, 2 blocked and 20 pending tasks. Resume TH-006 when an
approved REAL project/AOI version or approved WGS84 boundary is supplied, using
the documented summer acquisition window and any applicable source/access
reference. No new task was completed, no scientific result was claimed, and no
commit, deployment, volume deletion or original-data deletion occurred.
