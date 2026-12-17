# GIS data and scientific restriction report — 2026-12-06

## Protected baseline

The original THERMA 2.0 archive remains at
`.artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz`, 411 verified source files,
SHA256 `bca183b86c43a97a85cf5a3c89a5f1c609c79fb7a560e9e5f93cf3228c1d50c3`.
The builder now refuses to overwrite that existing path. A GIS bundle uses a separate
explicitly versioned path. No commit or external publication was performed.

`python3 scripts/package_research.py --verify .artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz`
passes; final evidence is `.artifacts/TH-032/baseline-final.log`.

## Exact retained data comparison

Read-only fingerprints are in `.artifacts/TH-029/preservation-before.json`,
`.artifacts/TH-031/preservation-originals.json` and
`.artifacts/TH-032/preservation-{before,final}.json`. All original thermal, optical,
persistence, component, urban-object, acquired-asset, approval and manifest row
fingerprints match. Original protected environment/storage configuration, prototype,
approved boundary files and V1–V10 migration hashes are unchanged. Additive V11
stores project basemap configuration and is unchanged since TH-031. All original
Docker volume names remain present; isolated installation volumes are retained.
No destructive database operation or volume deletion was performed. Presence of
volume names is not a byte-level audit of every unrelated Docker volume.

The original retained study has 708 valid LST cells, 699 valid NDVI cells, 708
five-date persistence cells, three components comprising 13 cells and 5,048 mapped
urban objects. Thermal acquisitions are June 4, June 20, August 23, September 8 and
September 24, 2023; the optical source is September 30, 2023. The approved window
includes 2023–2026, which does not establish observations in later years.

Four additive immutable COG display preparations reuse the retained successful LST
grids. Every preparation reports sourcePixelsUnchanged=true; no acquisition,
scientific LST/NDVI/persistence processing or original successful job was repeated.
Exact source/result identities and commands are in TH-031.md. Only these new run
IDs are excluded when comparing original data/manifests:

- cf59bef3-1df4-4c4d-8bc9-072fc026d40c
- 0d241db1-db4f-46e6-ae52-c8e07a8f445c
- 34595ef0-da2c-4ed5-ad2a-f0e63a6e9d42
- 7d0582fe-6f5e-46ee-bc4b-bb9f810709c2

Reproduce the final capture with `python3 scripts/gis_preservation.py
.artifacts/TH-032/preservation-final.json` and four repeated `--exclude-run UUID`
arguments above. Compare database/protectedFiles exactly with the TH-032 before
capture and require its original volume set to remain a subset. Final active jobs: 0.
Browser acceptance adds immutable USER PROPOSAL versions; all 119 versions captured
before TH-032 retain exact row hashes. `proposal-preservation.json` records the
final additive count. User proposal geometry is not observational or scientific data.

## Scientific and security restrictions

All original task scientific gates exactly equal the protected archive. All 62
retained science/review/approval source documents and algorithm files compared with
its manifest have identical SHA256 hashes; `scientific-preservation.json` records
this check. TH-012-E is COMPLETED; TH-012 parent/S remain BLOCKED;
TH-012-V is NOT_PERFORMED. Comparability policy remains DRAFT; all original
acquisition pairs remain PENDING_REVIEW. Engineering checks are not validation.

REAL and SYNTHETIC workspaces remain separate. Project membership, JWT verification,
exact AOI/publication identity, same-origin private tiles and original release policy
remain enforced. GIS integration tests deny anonymous/outsider/wrong-AOI reads,
invalid sources, unsafe registry configuration and release promotion. Scientific and
operational exports return 409; no client setting can authorize release. Bearer
tokens stay in memory/headers and never tile URLs or persisted map preferences.

LST, air temperature and UTCI remain distinct. Shadow/shade hours, real population,
site feasibility, calibrated cooling, intervention effect and independent accuracy
remain null/unavailable with explicit reasons. WorldCover is 2021 historical context;
current OSM records do not establish 2023 occupancy or thermal causes. Geometry is
footprint only. No new scientific acceptance work, model, causal attribution or
personal heat-risk inference was introduced.
