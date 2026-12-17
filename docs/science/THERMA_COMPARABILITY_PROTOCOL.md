# THERMA Scientific Comparability Protocol v1.0

Status: **DRAFT — proposed for qualified review, 2026-12-05**. No scientific
approval, independent validation or release authorization is recorded. The
[versioned policy](policies/therma-comparability-v1.0.0.json) intentionally contains
null scientific tolerances. Null means unresolved, never unlimited. All proposed
rules, including inherited numerical conventions, require applicability review.

## Authority, estimand and scope

Preserve [A01/A02/A04](../03-science.md), the scientific addendum, original TH-012
acceptance and [ADR 0019](../adr/0019-dual-track-dependencies.md). TH-012 requires
at least five real scientifically comparable acquisitions. A smaller defensible
subset can inform research but cannot complete TH-012. E engineering completion,
S scientific acceptance, V independent validation and release remain separate.

The approved study is Al Reem proposal v1, June–September 2023–2026, geometry
SHA-256 `49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124`.
Input CRS EPSG:4326; analysis EPSG:32640; fixed 100 m grid. Existing observations
sample five late-morning dates in 2023 only. The approved window is not evidence
of observations in every year or season. No external rural reference AOI is approved.

The present estimand is the proportion of **sampled, valid dates** on which a
cell's observed LST exceeds that acquisition's fixed urban reference median by
the configured anomaly threshold. It is descriptive urban-relative surface
temperature persistence, conditional on the retained QA and sampling. It is not
long-term climatic frequency, a causal effect or matched nonurban SUHI. LST is
radiometric surface skin temperature; station air temperature and modelled UTCI
are different quantities [R1,R2]. Negative anomalies and real zero values remain
valid. No direct air-temperature, UTCI, cooling or personal heat-risk inference.

## Scientific basis and limits of transfer

R1/R2 explain the effects of thermal footprint, viewing geometry, emissivity and
atmospheric correction. USGS documents product QA, missing emissivity support and
artifacts [U1–U3]. These support preserving native evidence and assessing retrieval
limitations; product-level validation is not local Al Reem independent validation.

Hot desert cities can show daytime urban cool islands; reference choice and
seasonality matter [R3]. Arabian Gulf sea/land breezes vary spatially and through
the day [R4]. Thus the same satellite clock time and summer label do not establish
equivalent coastal weather. These publications support checking forcing and
surface context; neither supplies a transferable Al Reem pairwise temperature,
humidity, wind, solar-angle or antecedent-rainfall acceptance tolerance.

LCZ describes site context for urban temperature studies [R5]; it supports explicit
surface/site characterization, not automatic thermal matching or a numerical
coastal-distance caliper. R6/R7 support retrieval uncertainty and cloud-proximity
assessment. R8 characterizes ERA5-Land as coarse hourly land reanalysis. R9 shows
that clear-sky sampling can bias SUHI estimates, especially in humid cities. Its
reported effect sizes are not transferred to this arid coastal AOI. These findings
motivate sensitivity and limitations, not invented corrections.

## Acquisition compatibility and quality

1. Require immutable scene identities, native MTL/STAC hashes, original thermal
   and QA hashes, L2SP product/sensor/version, acquisition UTC and local time, solar
   elevation/azimuth, processing run IDs and fixed grid/support. Preserve seven
   fractional digits in native MTL strings. Six-digit published timestamps are
   documented truncations, not new observations or a reason to replace originals.
2. Keep approximately 100 m native thermal sampling distinct from 30 m delivered
   pixels and the 100 m analysis grid [U1,R1]. Match sensor/product; any mixed-sensor
   proposal needs a separately reviewed harmonization method.
3. Preserve fill/cloud/dilated cloud/cirrus/shadow/snow masks, saturation/terrain
   flags, water exclusion, ST_QA units, ST_CDIST and valid native area fractions.
   ASTER gaps remain null. Scene cloud percentage cannot stand in for AOI QA [U2,U3].
4. Report accepted grid area, native valid land area and reference validity
   separately. Mixed AOI boundary cells remain null with original reasons. Do not
   claim their missing support is thermally cool or absent. Check common support
   across dates and investigate any mask-correlated spatial selection.
5. Review emissivity/surface-change risk, atmospheric humidity and coastal mixed
   footprints. USGS known issues are product limitations; they do not establish
   that a particular retained cell is erroneous [U3].

## Meteorological evidence and temporal alignment

Keep NOAA ISD station-point observations OBSERVED and NASA POWER background
MODELLED [N1,P1]. Air temperature, dew point/humidity, wind speed/direction,
shortwave radiation and wetness history are candidate dimensions. Source choice,
mandatory dimensions, substitution and scientifically justified exemptions must
be recorded before acceptance. ERA5-Land is the A04 background source; POWER is
supplementary candidate evidence, not an approved silent replacement. A change to
the scientific source method requires owner authorization as well as review.

Require station identity/history, location, terrain/coastal exposure, instrument
heights, siting, calibration/quality information and temporal support sufficient
for the intended claim. Station elevation is not instrument height. Neither an
airport point nor a coarse grid is a 100 m urban-cell observation. A point response
coordinate does not identify a model source-grid center or prove representativeness.

Retain actual report timestamps, all duplicates/report types, QC codes, sentinels,
source units and receipts [N1]. This assessment shows the nearest before/after
report labels. For diagnostic envelopes only, finite values with ISD QC 0/1/4/5
are used provisionally; this is a proposed review choice, not an approved station
QA policy. Do not average duplicate reports into artificial independent samples.
Wind-direction differences use circular separation; missing/variable wind remains
unknown. A zero meteorological measurement is retained only if actually reported.

No overpass interpolation is currently justified. Report actual offsets and hour
labels. POWER hourly radiation remains Wh/m² with unresolved exact averaging
bounds, not instantaneous W/m² at overpass. A reviewer must justify station time
tolerance, source averaging support, any interpolation and allowed weather/solar
differences for this AOI. Air/dew/wind pair diagnostics use the largest difference
between retained bracket values within each station, then the larger station
difference. This conservative diagnostic mixes timing/report variation with date
differences; it is not a point estimate, confidence interval or accepted test.

Antecedent wetness requires an explicitly justified period and relevant rainfall,
irrigation or surface/soil information. Five acquisition-day POWER precipitation
series do not establish equivalent antecedent dry conditions. Additional same-day
ISD fields and the two retained annual archives remain available for review; an
antecedent variable/window has not been selected. No arbitrary dry-day count or
precipitation cutoff is introduced. A waiver must explicitly narrow claims and
explain the remaining bias; it cannot silently manufacture missing evidence.

## Reference selection and stability

The retained URBAN_RELATIVE reference has fixed membership of 708 full accepted
cells, a separate median per acquisition, and no rural/nonurban interpretation.
It meets the inherited numerical support checks. Physical surface stability across
dates has not been established by fixed membership alone. Review contemporary
surface changes, irrigation, shoreline/reclamation and masked/valid support.

For genuine matched-reference inference, a qualified reviewer must define the
estimand and eligible contemporary surfaces, then document an inventory of members,
surface-class evidence/date/QA, elevation, coastal distance/exposure, acquisition
conditions and thermal footprint. Avoid selecting references on the observed
hotspot outcome. Specify which covariates are confounders and which define the
intended urban/nonurban contrast; do not adjust away the estimand by accident.
Record membership, matching balance, exclusions, unresolved differences and
separate approval. Matching calipers and stability tolerances remain null pending
justification. Any outside-AOI reference requires owner scope approval.

WorldCover 2021 is historical; Sentinel NDVI from 2023-09-30 is one optical date;
OSM is a 2026 context snapshot. None supplies a contemporary multi-date matched
inventory, elevation assessment, coastal matching or canopy fraction. Reference
half-support tests are spatial stress tests, not approved nonurban controls.

## Numerical register: inherited settings and proposed diagnostics

The references justify considering the listed dimensions. They do **not** validate
THERMA's inherited numerical values. No new production defaults are installed.

| Setting | Basis / scientific justification | Al Reem applicability and limitation | Status |
| --- | --- | --- | --- |
| ≥5 distinct acquisition dates | Original TH-012/A02 requirement; temporal replication matters [R1,R9] | Only five 2023 dates exist; not a power calculation or climatological sufficiency result | Unchanged acceptance floor; scientific applicability pending |
| 100 m fixed grid | Native Landsat thermal sampling [U1,R1] and A01/A02 | Avoids claiming independent 30 m thermal detail; mixed footprints remain | Inherited method |
| 70% scene and reference validity; ≥30 reference cells | A01/A02 support conventions, not published universal cutoffs [R2,R5] | 708 common accepted cells; coverage cannot establish representativeness or independent sample size | Inherited research conventions; proposed for review |
| Native ST_QA ≤3 K; cloud distance ≥1 km; native valid fraction ≥0.7; exclude mixed AOI boundary | Retained A01 configuration; U2/R6/R7 explain QA/uncertainty | ST_QA is not an accuracy guarantee or total-error bound; no local validation | Inherited research conventions; proposed for review |
| Clock span ≤1 hour | Existing A02 technical grouping; R1/R4 motivate time alignment | Actual maximum pair span ≈42.83 s; solar elevation still spans ≈11.21° | Technical prefilter, not scientific approval |
| Anomaly ≥3 K, persistence ≥0.6, 8-neighbour components, ≥3 cells | Existing A02 conventions; R1/R3 justify relative surface analysis, not these values | Five-date persistence changes in steps of 0.2; connected area is not independent thermal replication | Inherited exploratory settings, unchanged |
| Date bootstrap 200 draws, seed 42, 95% percentile interval | Existing A02 reproducibility convention; dates rather than pixels are resampled | Only five observed dates; interval omits systematic/source/representativeness uncertainty | Inherited diagnostic, not validation |
| Candidate cloud exclusion ≥5 km | R7 reports cloud-distance/transmission-dependent Landsat-7 validation; 5 km is a published bin boundary | Landsat-9 coastal land transfer unvalidated; original transmission condition not established. June coverage drops materially | Proposed **sensitivity only**, not a recommended acceptance cutoff |
| Hypothetical anomaly perturbations ±6 K | Arithmetic stress of opposite ±3 K retrieval/reference perturbations using the inherited QA ceiling [U2,R7] | ST_QA does not bound actual error; ±6 K is neither a confidence interval nor a validated bound | Diagnostic only; no probability claim |
| Weather/solar/time tolerances, antecedent duration, contemporary matching calipers | R1–R5,R8 motivate the dimensions; no applicable universal numerical rule found | Must be justified against Al Reem evidence and intended claims; null in policy | Proposed dimensions, **values unresolved** |

Weather sensitivity evaluates every finite **observed pair-distance breakpoint**
one factor at a time. The resulting ranges are empirical summaries, not proposed
scientific thresholds supported numerically by the literature. Directional
reference halves use observed coordinate medians, with no temperature-based choice.
Neither procedure selects an optimum or relaxes five-date acceptance.

## Classification, policy lifecycle and uncertainty

The bounded engine `comparability_policy.py` evaluates configurable rules with
units, rationale and reference IDs. DRAFT → PENDING_REVIEW → APPROVED or REJECTED;
pending can return to draft, approved can be SUPERSEDED. Rejected/superseded versions
are terminal; changed rules/evidence require versioned reassessment and new review.

Candidate outcomes: COMPARABLE (all required evidence/rules pass),
CONDITIONALLY_COMPARABLE (only explicitly conditional limitations remain),
NOT_COMPARABLE (a required rule fails), INSUFFICIENT_EVIDENCE (required evidence or
tolerance missing). The authoritative result remains PENDING_REVIEW without an
approved complete policy and a trusted qualified review of the exact policy and
evidence digests. Conditional results cannot close the five-scene acceptance gate.
Nulls and failures are both retained; missing inputs never silently pass.

A defensible group needs all unique pair comparisons, at least five distinct dates
for TH-012 and review of common reference/support. A chain A–B–C is insufficient
if A–C fails. Exhaustive complete-link subsets are bounded to ten scenes. Group
evaluation recalculates rules and cannot trust a supplied pair approval label.

No production attestation registry exists. Offline JSON, task status, owner
engineering permission and software tests cannot authenticate a scientific reviewer.
The engine's trusted resolver is a server-owned integration boundary and is absent
from all project CLI executions. Backend AnalyticalProductPolicy continues to deny
scientific and operational release even for a manifest claiming APPROVED. Legitimate
review evidence must be recorded through the existing project review/evidence
process; enabling future restricted release remains a separate implementation and
authorization task. This work creates no public approval endpoint.

Assess measurement/retrieval uncertainty (emissivity, atmosphere, cloud distance,
mixed pixels), temporal/spatial sampling, station/model representativeness, reference
choice and algorithm/configuration sensitivity separately. An anomaly shares
measurement errors with its reference; independence cannot be assumed. Do not turn
pixel counts into temporal degrees of freedom. Preserve original date-bootstrap
intervals while stating their limited scope. No total uncertainty interval or
local validation statistic can be estimated credibly from the current evidence.

## Acceptance and review

Use the [review package](../validation/TH-012-S-review-package.md) and
[checklist/template](../validation/TH-012-S-review-checklist.md). Approval must
identify a qualified reviewer, scope/claims, complete rule values and justifications,
exact source/policy/assessment digests, each acquisition and all pairs, reference
method, exclusions, limitations and an explicit decision. Owner approval is also
needed for scientific-method/scope changes. No automatic reviewer identity or
signature is supplied. Independent LST validation remains NOT_PERFORMED.

TH-012-S remains BLOCKED unless all original applicable criteria, complete legitimate
policy approval, ≥5 scientifically comparable acquisitions and applicable reference
requirements are satisfied. If evidence is rejected or fewer than five qualify,
document the deficit; acquire new evidence only within authorized scope and method.
Research engineering can continue under ADR 0019 without scientific promotion.

## Verified reference register

Publication metadata was checked against Crossref DOI records and publisher or
authoritative product pages on 2026-12-05. The [machine register](references-v1.0.0.json)
records verification URLs and hashes of local DOI metadata. Findings below are
published science; the rules proposed above are THERMA-specific interpretations.
No publication endorses this project or its policy.

- **R1:** Voogt, J.A. & Oke, T.R. (2003). *Thermal remote sensing of urban climates*.
  Remote Sensing of Environment 86(3), 370–384. [DOI](https://doi.org/10.1016/S0034-4257(03)00079-8).
- **R2:** Li, Z.-L. et al. (2013). *Satellite-derived land surface temperature:
  Current status and perspectives*. Remote Sensing of Environment 131, 14–37.
  [DOI](https://doi.org/10.1016/j.rse.2012.12.008).
- **R3:** Lazzarini, M., Molini, A., Marpu, P.R., Ouarda, T.B.M.J. & Ghedira, H.
  (2015). *Urban climate modifications in hot desert cities: The role of land cover,
  local climate, and seasonality*. Geophysical Research Letters 42(22), 9980–9989.
  [DOI](https://doi.org/10.1002/2015GL066534).
- **R4:** Eager, R.E., Raman, S., Wootten, A., Westphal, D.L., Reid, J.S. &
  Al Mandoos, A. (2008). *A climatological study of the sea and land breezes in the
  Arabian Gulf region*. Journal of Geophysical Research 113, D15106.
  [DOI](https://doi.org/10.1029/2007JD009710).
- **R5:** Stewart, I.D. & Oke, T.R. (2012). *Local Climate Zones for Urban
  Temperature Studies*. Bulletin of the American Meteorological Society 93(12),
  1879–1900. [DOI](https://doi.org/10.1175/BAMS-D-11-00019.1).
- **R6:** Malakar, N.K., Hulley, G.C., Hook, S.J., Laraby, K., Cook, M. & Schott,
  J.R. (2018). *An Operational Land Surface Temperature Product for Landsat Thermal
  Data: Methodology and Validation*. IEEE TGRS 56(10), 5717–5735.
  [DOI](https://doi.org/10.1109/TGRS.2018.2824828).
- **R7:** Laraby, K.G. & Schott, J.R. (2018). *Uncertainty estimation method and
  Landsat 7 global validation for the Landsat surface temperature product*.
  Remote Sensing of Environment 216, 472–481.
  [DOI](https://doi.org/10.1016/j.rse.2018.06.026).
- **R8:** Muñoz-Sabater, J. et al. (2021). *ERA5-Land: a state-of-the-art global
  reanalysis dataset for land applications*. Earth System Science Data 13, 4349–4383.
  [Publisher/DOI](https://essd.copernicus.org/articles/13/4349/2021/).
- **R9:** Yang, Q. et al. (2024). *Satellite Clear-Sky Observations Overestimate
  Surface Urban Heat Islands in Humid Cities*. Geophysical Research Letters 51(2),
  e2023GL106995. [DOI](https://doi.org/10.1029/2023GL106995).
- **U1:** USGS, [Landsat Collection 2 Surface Temperature](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature).
  Product identity/scaling and acquisition support; not a THERMA threshold source.
- **U2:** USGS, [Collection 2 Quality Assessment Bands](https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands).
  Mask definitions and ST uncertainty; not independent site validation.
- **U3:** USGS, [Collection 2 Known Issues](https://www.usgs.gov/landsat-missions/landsat-collection-2-known-issues).
  Missing ASTER support, blockiness and emissivity vegetation-adjustment limitations.
- **N1:** NOAA NCEI, [Integrated Surface Database](https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database)
  and [ISD format specification](https://www.ncei.noaa.gov/data/global-hourly/doc/isd-format-document.pdf).
  Station reports, encoding and QC; no automatic Al Reem representativeness.
- **P1:** NASA POWER, [API documentation](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/)
  and [source-resolution guidance](https://power.larc.nasa.gov/docs/tutorials/).
  Hourly/coarse support; no local 100 m weather or approved A04 substitution.
- **A01/A02:** THERMA [original scientific methodology](../03-science.md) and
  preserved source manifests. These are project conventions, not external science.
