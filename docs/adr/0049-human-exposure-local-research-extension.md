# ADR 0049 — Owner-authorized TH-017 local population engineering extension

2026-12-12. Accepted engineering decision. The owner approved the prepared F0–F7
scope as an extension of existing TH-017. Preserve its original completed acceptance
history and schema-3 typed edges. Do not create TH-033–046. This supersedes ADR0048's
tracking blocker only. TH-012-E COMPLETED, S BLOCKED, V NOT_PERFORMED and comparability
DRAFT remain unchanged; owner engineering approval is not scientific approval.

## Exact source and local rights

[Product6514](https://hub.worldpop.org/geodata/summary?id=6514) identifies the spatial
distribution of population in2020, United Arab Emirates; persons per native WGS84
3arc-second pixel, Random Forest dasymetric redistribution, production2018-11-01.
The retained exact file is `are_ppp_2020.tif` in Global_2000_2020/2020/ARE, without
UN adjustment; no separate semantic version is published. Catalogue, production
date, URL and SHA256 identify this immutable version. The linked
[product model report](https://hub.worldpop.org/tabs/gdata/html/6514/report_prj_2020_ARE.html)
describes administrative-count disaggregation using RF covariates, with an Oman-based
model and OSM road/waterway covariates. Model diagnostics are not independent UAE
validation. Residential estimates do not measure people present at overpass.

The exact product page lists [CC BY4.0](https://creativecommons.org/licenses/by/4.0/legalcode.en)
and an OSM-derived-data [ODbL exception](https://opendatacommons.org/licenses/odbl/1-0/).
CC BY permits reproduction/adaptation with attribution, licence/source links and
modification notices when shared. ODbL permits use and derivative databases under
section3.1; public derivative use/conveyance triggers attribution/share-alike and
access conditions in section4. Both permit the authorized private local research
processing and visualization. Applicability of the exception to this final modelled
product remains unresolved; do not assert an unrestricted CC BY-only release.

Keep both licence links, WorldPop/CIESIN2018 attribution, Global High Resolution
Population Denominators Project, Bill & Melinda Gates Foundation OPP1134076 and
DOI10.5258/SOTON/WP00645. Credit © OpenStreetMap contributors for the listed covariates.
Retain the full official recommended citation in metadata. Explicitly mark cropped
native-window COG conversion, density and areal summaries as THERMA derivatives.
External population data/derived-value distribution, affected downloads, map
snapshots and release archives remain disabled until applicability/obligations are
resolved. Metadata-only attribution/limitations may be exported. Existing archives
remain immutable; future packaging must exclude runtime population originals/assets.
No external publication is authorized by this decision.

## Implementation boundary

Reuse existing durable leases, checksum-addressed storage, independent science-API
reproduction, atomic manifest publication, Spring authorization, existing private
COG serving and single Concept B map. No microservice or scientific gate promotion.
Retain original bytes; use a bounded full-native-cell window intersecting the AOI.
Area weighting uses complete native footprints in equal-area EPSG6933, never clipped counts
or bilinear resampling. NoData stays unknown, valid zero remains zero; no missing
coverage extrapolation. Single-date LST overlap is descriptive and retains distinct
2020 population,2023 thermal and2026 facility vintages. Persistence-based population
claims, personal risk, health/occupancy inference and arbitrary scores stay disabled.

## Equal-area correction before final acceptance

The continuation explicitly requires geodesic/equal-area population areas. The first
local engineering publication used the prepared slice's UTM area assumption and is
retained as superseded evidence. It is excluded from the current source inventory
and query/tile eligibility. Additive population allocation1.1.0 uses EPSG6933 equal-area
footprints/intersections/density denominators, with retained1.0.0 core validation via
actual geometry transformation to its required UTM CRS. Original1.0.0 source and tests
remain byte-identical. UTM32640 remains appropriate for existing metre buffers and
authorization clipping; response metadata distinguishes those support areas. Native
count values and NoData are unchanged. Publish a new immutable population1.1.0 run;
never overwrite the retained1.0.0 run, original datasets or archives.

## Target geometry and optical context corrections

Actual clipped thermal selections can contain positive-area EPSG6933 slivers that
degenerate under inverse projection to UTM. Preserve them and validate target geometry
and overlap in the analysis CRS. Retain original core validation of native source
counts, lineage, boundedness and source grids through real UTM transformation.
No sliver population is dropped; the retained real selection is a regression fixture.

NDVI spatial summaries belong to selected facility context in this extension. Do not
run an unused whole-AOI optical intersection after a population/LST summary. Retain
exact optical source authorization/provenance and an explicit facility-required
reason for absent context. This corrects functional request scope without changing
any optical algorithm, dataset, database timeout or performance configuration.
