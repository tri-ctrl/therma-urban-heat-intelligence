# ADR0050 — Descriptive facility comparison in the existing workspace

Owner engineering approval, 2026-12-15. Extend completed TH-017/TH-031/TH-032
through FC0–FC6 execution checkpoints; preserve the schema-3 roadmap and all
scientific acceptance. F0–F7 ingestion and validation are reused.

Reuse retained urban features, stable IDs, published-source authorization, metre
buffers, EPSG:6933 population allocation, Concept B and the single MapLibre map.
Keep at most five facility references in mounted study state; never persist them
across authorized studies. A bounded, sequential comparison adapter is justified
to enforce one shared source/buffer tuple, consistent geographic support and exact
buffer-overlap disclosure. No new service or persistence/migration is required.

Buffers follow existing EPSG:32640 semantics and are clipped to the unchanged
authorized AOI. Area denominators use EPSG:6933, matching population summaries.
LST and NDVI means use area-weighted accepted published cell footprints. Coverage
describes accepted cell support; native within-cell QA remains in source evidence,
without inferring subcell valid locations. Missing sources and unsupported/partial
support stay explicit; valid zero remains numeric. Values on differing valid
supports disclose their coverage and cannot establish a whole-buffer comparison.
Never sum overlapping population buffers. NDVI is not measured canopy cover;
modelled residential population is not occupancy or facility use. LST is surface
temperature, not air temperature or personal heat exposure.

Comparison is authorized local research only. No comparison value export, printing,
generated snapshot, composite score, risk ranking or release is added. Existing
metadata-only source export and product-specific population redistribution denial
remain. TH-012-E COMPLETED, S BLOCKED, V NOT_PERFORMED and policy DRAFT are unchanged.
