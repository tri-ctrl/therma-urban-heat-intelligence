# TH-012-S targeted evidence — executed verification

Prepared 2026-12-05. Scientific parent/S BLOCKED; E COMPLETED; V NOT_PERFORMED.
Policy DRAFT; all ten existing pairs PENDING_REVIEW/proposed INSUFFICIENT_EVIDENCE.
This is engineering/evidence verification, not scientific approval or validation.

Read AGENTS, README, SESSION_STATE, TASK_STATUS, CONTINUATION, roadmap/ADR0019,
product/UI/architecture/science/addendum/Docker references, existing review package,
protocol/policy, acquisition assessment, sensitivity and unsigned approval template.
Relevant `.agents/skills` remains absent in this checkout/ancestor locations.
Preserved all existing user changes. No subagents, commits or external publication.

## Evidence improvements actually executed

`scripts/improve_th012_evidence.py` adds bounded anonymous metadata discovery and
offline extraction around existing evidence. It does not rebuild the policy engine,
submit ingestion jobs or process additional satellite images. Output files refuse
to replace different existing bytes. Explicit network modes are separate from
ordinary offline report generation.

- Queried the exact AOI bounding box in four separate June–September2023–2026
  seasons against existing Planetary Computer Landsat and Earth Search Sentinel2
  catalogues. Followed actual GET pagination to exhaustion. Retained129 intersecting
  Landsat items (120L8/L9,9incompatibleL7) and434optical items:563total. Per-page
  original bytes, request/status/time receipts, item hashes and scope/quality data
  are retained. Geometric footprint and actual QA-valid coverage remain distinct.
- Retrieved four small native MTL XMLs (22,466/22,467/22,464/22,710bytes for
  Aug07/Jul22/Jul06/Jun12 respectively) using the existing anonymous provider signer.
  Verified product identities and seven-digit native times against STAC. Signed
  URLs were used only in memory; receipts contain unsigned original URLs and
  checksums. Initial retrieval used a bounded one-off Python GET; the exact
  selection/access behavior is now codified in `--candidate-metadata`. Its executed
  replay verifies the four retained originals without network transfer.
- Reused324station reports,840background values, station history and both annual
  archives. Exposed coordinates/elevation discrepancies,8.771/25.422km station
  distances and missing instrument metadata. Decoded28/32annual AA precipitation
  groups, but **zero in June–September2023** at either station. No rainfall zeros,
  dry-day counts or antecedent window inferred. Independently tested this absence
  against original annual bytes.
- Exposed99actual same-day pre-overpass reports from the retained normalized bundle,
  including actual offsets, temperature/dew point/wind/QC/duplicates. Available
  support is not an approved antecedent duration; prior-day weather methods,
  precipitation/wetness, irrigation and coastal representativeness remain unresolved.
- Inventoried nearby contemporary optical dates and separate reference categories.
  No imagery downloaded, current class assigned, new matched member selected or
  contemporary stability claimed. SCL5 does not distinguish bare/built surfaces.
- Reused existing sensitivity results to report all45configuration-pair comparisons,
  exact cell additions/removals, supported classification agreement and component
  intersections/unions. Unknown sample support gives null agreement rather than
  treating an empty insufficient-sample result as absence. Original sensitivity
  files and published A02 remain byte-for-byte intact.
- Updated existing review package/checklist with complete criterion matrix,
  source-specific gaps, qualifications, collection order and unsigned decisions.
  No completed literature review, ERA5 credential probe or original ingestion repeated.

## Exact reproduction and results

Run from repository root. Native test image uses the pinned existing science stack.
The two explicit network modes are metadata-only and idempotently reuse receipts.
The normal command runs with no network and no database credentials.

```sh
python3 scripts/improve_th012_evidence.py --discover
python3 scripts/improve_th012_evidence.py --candidate-metadata
docker run --rm --network none --memory 768m -v "$PWD:/workspace" -w /workspace -e PYTHONPATH=/workspace/packages/science:/app therma-science-worker-test python scripts/improve_th012_evidence.py
docker run --rm --network none --memory 768m -v "$PWD:/workspace" -w /workspace -e PYTHONPATH=/workspace/packages/science:/app -e THERMA_REAL_TARGETED_EVIDENCE=1 therma-science-worker-test python -m unittest discover -s tests/integration -p check_th012_targeted.py -v
make check
make smoke
npm --prefix packages/contracts run check
python3 -O scripts/check_status.py
git diff --check
```

Final targeted tests **5/5,2.159s**: exact offline reports/native metadata/scope;
unchanged ten scientific pair outcomes; independent summer precipitation absence;
cell-level classification accounting; actual pre-overpass support and null window.
Original report counts/hashes and original-policy status are checked. No fabricated
real observation is used; the unsupported-comparison unit fixture is explicitly
SYNTHETIC and never attached to a project.

Raw requests, failed attempts, exact logs and before/after fingerprints are in
`.artifacts/TH-012-S-targeted`. Final logs: discovery-host.log,
native-metadata-replay.log, offline-with-antecedent.log, targeted-tests-final.log,
final-check.log, final-smoke.log, final-contracts.log and services-final.txt.

The first worker-container discovery failed TLS certificate verification before
retrieving data; discovery ran on the existing trusted host TLS stack, with
verification enabled and no CA/configuration changes. A first offline run started
before final discovery receipts existed and correctly failed missing input. Completed
discovery then replayed successfully. Initial report drafts are retained in
preliminary-reports; final reports include four native MTL receipts. The first NOAA
format URL returned HTML despite HTTP200; it was excluded. The official `/pub/data/`
PDF returned a real PDF and is retained/hash-bound in weather evidence. A `.txt`
variant returned HTTP failure. No HTML was treated as scientific data. A few failed
shell text searches/document patches made no changes; their corrections did not
affect any scientific observation, criterion or configuration.

## Final report file SHA-256

| File in TH-012-S/targeted-v1 | SHA-256 |
| --- | --- |
| acquisition-inventory.json | `6222f3365365034e8498eb81deb90712bf1142d761ecdb31218bb655b7e45eaf` |
| meteorological-completeness.json | `faeae862bba24b8d79990c3862be087c15076915aef4f22fb641ffe918c8d108` |
| antecedent-weather-support.json | `533258bdb3a82c58c90d997aeba31966cd5dd3e18f031fe9f7db52d4bbf80be5` |
| reference-evidence.json | `6779e2ecc64a1a62d13a01344fd3ce4991e1f3f9b126e8317df59bb4f767c506` |
| classification-agreement.json | `856fe300fa3ccd36fe38bc95fccbc24b990689690de21ba0d9fed795849f5a7f` |

## Engineering continuation actually completed

After targeted evidence work, reconciled the exact active TH-016 foundation and
completed its research API/UI vertical slice. Then selected TH-017 and TH-018 in
lowest-numbered typed implementation order. Exact commands/results/failures are in
[TH-016](TH-016.md), [TH-017](TH-017.md), [TH-018](TH-018.md) and ADR0024–0026.

- TH-016: Java21,frontend34, real diagnosis2(all3components), related profile2/context4,
  new browser3 and related browser6 passed. Descriptive LST/NDVI and mapped spatial
  co-occurrence retain provenance; vegetation coefficient/model metrics unavailable.
- TH-017: Java22,frontend36,native science87, real exposure2(all3components×4buffers),
  browser3 passed. Population conservation3 explicit synthetic tests passed; actual
  population, occupancy and person-hours remain null with reasons.
- TH-018: frontend39, browser3 passed. Every selected profile/diagnosis/exposure
  finding has source/limitations controls and authenticated manifest retrieval;
  statistical confidence is not invented from methodological agreement.
- Final repository15/15, Compose config, native service smoke, contract freshness,
  status validation with assertions disabled and diff checks pass. No isolated
  full-stack outage/migration rerun is claimed; unchanged infrastructure did not
  require one. Existing privacy suites were extended for future isolated runs.

## Preservation and remaining blockers

Read-only exact SQL:

```sh
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U therma -d therma -Atq < .artifacts/dual-track/capture.sql > .artifacts/TH-012-S-targeted/after-final.json
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U therma -d therma -Atq < .artifacts/dual-track/counts.sql > .artifacts/TH-012-S-targeted/counts-final.json
```

Before/after JSON equal: V1–V9 migration checksums, thermal/vegetation rows,
hotspot cells/components, acquired assets and study approvals. Original708LST,
699NDVI,708classified context cells,708five-date persistence cells,3components/
13cells and5048urbanobjects unchanged; urban row hash
`c418c0f5950cac8203fef7fc53bfc229` unchanged. Exact captured file hashes for
prototype, AOI/proposal/approval, all science references/policy, original assessment/
sensitivity/native-QA JSON and migration SQL all unchanged. Source datasets/runs,
native times, units and QA remain intact. Zero active jobs and nine healthy
development services. API/web updates only after verifying idle jobs; no DB migration,
original data recomputation, credential/configuration change, reset, volume deletion,
external publication or commit. Never ran `docker compose down -v`.

S remains BLOCKED: qualified legitimate policy/acquisition review, station instrument/
siting/coastal evidence, reviewed temporal/weather/antecedent criteria plus actual
wetness evidence, contemporary reference stability, and possibly more QA-qualified
dates. Genuine matched nonurban use has additional matching/scope/approval needs.
No approved scientific subset or comparable-scene count established. V remains
NOT_PERFORMED and backend restricted release denied. Engineering completion does
not satisfy any of these requirements. Review is not the only established gap.

Next implementation task **TH-019** (TH-024 also ready but higher numbered).
No interrupted implementation remains. Resume versioned recommendation rules and
constraint/missing-input tests under ADR0019, using actual diagnosis/exposure
provenance; missing feasibility inputs prevent feasibility claims. No automatic
scientific promotion, population estimate, cooling result or external release.
