# TH-012-S targeted evidence improvement

Prepared 2026-12-05. **Scientific acceptance BLOCKED.** TH-012-E COMPLETED,
TH-012-S BLOCKED, TH-012-V NOT_PERFORMED. Policy v1.0.0 remains DRAFT. All ten
existing pairs remain PENDING_REVIEW with proposed INSUFFICIENT_EVIDENCE outcomes.
This supplement adds evidence and identifies decisions; it supplies no approval.
The original protocol, acquisition assessment, sensitivity results and unsigned
approval template retain their original bytes. No completed literature review,
ingestion, A01 production calculation or published A02 calculation was repeated.

## Evidence gap matrix

Every draft policy rule is included below, with additional claim/approval gaps.
Passing a numerical prefilter does not resolve its scientific adequacy. Effort
estimates describe targeted work after the prerequisite decision; they are planning
estimates, exclude access delays and do not promise that the resulting evidence
will support acceptance. P0 means decide before collecting/processing more data;
P1 means useful existing evidence extraction; P2 is conditional new evidence.

| Priority / criterion (policy rule ID) | Existing evidence | Exact missing evidence | Automatic resolution? | Required source | Scientific limitations | Required reviewer decision | Expected effort |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P0 sensor (`sensor`) | Five Landsat 9 scenes; new L8/L9 inventory | Justified sensor grouping; cross-sensor harmonization if mixed | Metadata yes; equivalence no | Native MTL/STAC; appropriate sensor characterization | L8 support in A01 does not enable mixed-sensor A02 | Keep L9 group or define separate/harmonized L8 groups | 1–2 h metadata; 0.5–1 review day; harmonization study unestimated |
| P1 product (`product`) | C2 L2SP/T1 originals and hashes; four new native MTLs | Native/QA byte verification for unprocessed candidates | Partly, after selection | USGS C2 originals through existing approved provider | Advertised assets are not proven downloadable thermal data | Confirm eligible product/tier/version and atmospheric/emissivity limits | 1–3 h selected candidate audit |
| P1 spatial support (`grid`) | Exact approved 100 m EPSG:32640 grid; 708 common cells | Native valid support for each new candidate; view/path effects | Geometry yes; scientific adequacy no | Existing AOI, native QA, MTL | Path 161 footprint is not identical viewing support; 30 m delivery is not independent thermal sampling | Same-path preference and admissible geometry/support differences | 1–3 h per selected batch plus review |
| P0 coverage and retrieval QA (`coverage`) | Baseline 79.209268%; candidate 5 km excludes June dates | Justified ST_QA/cloud-distance/native fraction/coverage choices; local error evidence if demanded | Existing diagnostics yes; adequacy no | Retained ST_QA/ST_CDIST/QA_PIXEL/QA_RADSAT; new originals only after choice | Scene cloud 0% does not establish AOI quality; ST_QA is not total error | Select QA scientifically; specify emissivity, cloud, mixed-footprint exclusions | 0.5–1 review day; new QA batch hours after source selection |
| P0 clock (`clock`) | Exact seven-digit MTL times; maximum span 42.825197 s | Justification of inherited 1 h technical limit relative to claim | Time extraction yes; admissibility no | Native MTL and actual weather labels | Same clock does not imply same forcing | Approve/narrow clock criterion separately from solar/weather | 1–2 review h |
| P0 solar geometry (`solar`) | Elevation span 11.212635°; azimuth retained | Physically justified solar criterion or restricted claim | No automatic tolerance | Native MTL; actual forcing if selected | Season/solar variation confounds cross-date interpretation | Define dimension/limit or justified exemption; never fit limit to five-date completion | 2–4 review h; forcing work conditional |
| P0 station timing (`stationTime`) | Actual brackets around 06:00/07:00 UTC; offsets preserved | Admissible time support/interpolation/averaging rule | Offsets yes; rule no | Retained 324 station reports; official source timing documentation | Reports are not simultaneous with overpass; duplicates are not independent | Accept offsets, choose actual estimation method, or require better observations | 2–4 review h; operator evidence access-dependent |
| P0 sources and representativeness (`sourceDecision`) | NOAA station history; distances 8.77/25.42 km; annual coordinates/elevations vary | Instruments/heights, siting, exposure, calibration, relocation/report-source reconciliation, coastal validity | Partial metadata audit complete; physical suitability no | Station operator/NCM logbooks or authoritative WMO station records; reviewed background source | History elevation is not sensor height; coordinate differences do not prove a relocation | Establish sufficient metadata for intended claim; approve or reject airport/coarse model use | 0.5–1 review day; operator retrieval/access unknown |
| P0 air temperature (`airTemperature`) | QC-retained bracket differences 3.4–9 °C | Justified air-temperature comparability rule and accepted source/timing | Diagnostics yes; tolerance no | Existing ISD; alternative licensed source only if necessary | Air temperature cannot independently validate LST | Define required variable, tolerance/representation and limitations | 1–2 review h after source decision |
| P0 moisture in air (`dewPoint`) | Dew-point differences 2–12 °C; POWER RH retained | Accepted humidity/dew-point representation and tolerance | Diagnostics yes; tolerance no | Existing ISD/POWER or reviewed replacement | Humidity and surface moisture are different evidence | Decide mandatory moisture dimension and scientific tolerance | 1–2 review h |
| P0 wind magnitude (`windSpeed`) | Differences 1.6–6.2 m/s | Instrument height/exposure plus justified tolerance | Diagnostics yes; adequacy no | Existing ISD and operator metadata | Airport wind need not represent urban canopy wind | Define reference height/support and acceptable variation | 1–2 review h; metadata conditional |
| P0 wind/coast (`windDirection`) | Circular differences; June 20 missing direction; source flags retained | Sufficient directional evidence and coastal flow interpretation | Missing variable cannot be fabricated | Actual station reports/operator evidence; reviewed spatial background if needed | Variable/missing wind is not 0°; snapshot does not establish sea-breeze phase or coastal gradient | Decide required direction support and treatment of variable wind; do not infer breeze classification | 2–4 review h; additional source access unknown |
| P0 radiation (`shortwave`) | POWER 840 values overall; radiation differences 98.87–269.22 Wh/m² | Accepted source, exact integration bounds and solar-forcing tolerance | Hour labels/units yes; instantaneous forcing no | POWER technical support; ERA5-Land or actual observations if chosen | Official hourly API describes hourly averages; exact bin placement remains unverified; no instantaneous W/m² substitution | Accept hourly evidence for narrow claim or require aligned forcing | 2–4 review h; source retrieval conditional |
| P0 antecedent conditions (`antecedent`) | Both annual archives audited; **zero AA precipitation fields in study summer**; acquisition-day POWER only | Reviewer-defined variable/window plus actual precipitation history; local irrigation/surface moisture if required | Missing observations no; availability audit complete | Reviewed POWER/ERA5 precipitation or licensed station rain; irrigation/soil/surface records | No AA is unknown rainfall; same-day model zeros do not prove prior dryness or no irrigation | Decide rainfall versus wetness needs and window **before** requesting series; justify limited-claim exemption if defensible | 2–4 review h; selected public series 1–3 h; local moisture evidence unknown |
| P0 reference size (`referenceCells`) | 708 fixed cells; inherited minimum 30 | Scientific adequacy of spatial support for chosen reference | Count yes; independent sample adequacy no | Existing grid and prospective member inventory | Cells are spatially dependent, not 708 temporal replicates | Approve reference support in context of footprint/covariance | 1–2 review h |
| P0 reference validity (`referenceCoverage`) | Baseline 100% numerical reference validity | Native QA validity under final method for every eligible date | Conditional computation | Retained/new QA and selected membership | Validity is distinct from physical stability or class balance | Define coverage/common-support handling | 1–2 review h plus selected QA processing |
| P0 contemporary reference stability (`referenceStability`) | Fixed membership; one optical date; new contemporary optical inventory | Multi-date stable class/member inventory; construction/irrigation/coast evidence; elevation/exposure if matching | Availability yes; class/stability acceptance no | Authorized Sentinel L2A originals; verified current land-cover/site evidence | SCL5 mixes bare/built; 2021 WorldCover and 2026 OSM cannot assign 2023 stable classes | Select reference estimand/classes and acceptable temporal offsets/change evidence **before** processing | 0.5–1 review day; selected imagery/classification 1–3 engineering days, local evidence unknown |
| P0 sampling (`sampling`) | Five observed dates; three-date stricter-QA result; additional candidates discovered | At least five **scientifically comparable** qualifying dates under complete reviewed criteria | Eligibility calculation only after decisions/data | New inventory plus accepted weather/reference/QA evidence | More catalogue scenes do not cure clear-sky bias or establish climatology | Decide sampling/grouping by year/path/sensor; assess every selected date/pair and complete-link group | 0.5–1 review day plus conditional processing |
| P0 uncertainty (`uncertainty`) | Original bootstrap/stress tests; exact classification agreement and component changes | Qualified interpretation of correlated retrieval/reference error, sampling, class/meteorology uncertainty | Sensitivity summaries yes; total error/confidence no | Existing candidate outputs; independent comparison only if required | Method agreement is not confidence, accuracy or validation | Approve limits/claims; require further measurements if scientifically necessary | 0.5 review day; new validation study separately scoped |
| P0 inherited A02 method settings | 3 K anomaly, 0.6 persistence, 8-neighbour components/minimum3cells, 200 date-bootstrap draws/seed42 | Scientific justification and applicability of each inherited convention for the intended sampled-date claim | Sensitivity yes; adequacy no | Existing A02/protocol numerical register and retained candidate results | Threshold/component choices affect classification; bootstrap omits systematic uncertainty | Review exact fixed conventions and interpretation; authorize/version any actual method change without optimizing for13cells | 0.5 review day; reassessment conditional on justified change |
| P0 policy and actual review (all 8 domains) | DRAFT protocol/policy, unsigned template, ten pending pairs | Owner-designated qualified reviewer; complete justified rule values; authenticated decisions binding exact digests | No | Existing review workflow; real signed/authenticated evidence | Agent/file labels cannot supply legitimacy; no trusted release registry | Approve/reject/request evidence for exact acquisitions/pairs/group and claims | Reviewer scheduling unknown; 1–2 review days after adequate evidence |
| P2 genuine matched nonurban inference | Urban-relative alternative permitted; no approved matched inventory | Contemporary class, coast/elevation/exposure balance, stable membership, separate approval; owner scope authority if outside AOI | Matching software possible only after real inputs/method | Verified contemporary land-cover/terrain/coastal/site evidence | Water, bare construction and irrigated parks are not interchangeable controls | Choose estimand/confounders/calipers; approve scope before external reference collection | Method review 0.5–1 day; real evidence/access-dependent |
| Separate independent validation / release | V NOT_PERFORMED; backend denies restricted release | Appropriate independent LST comparison and all applicable release approvals | Tests cannot resolve | Actual appropriate independent measurements and authorized release evidence | Station air observations do not validate surface skin temperature | Separate validation and release decisions; not TH-012-E engineering | Separate study; unestimated |

## Additional acquisition discovery

The [complete machine inventory](TH-012-S/targeted-v1/acquisition-inventory.json)
contains **563 intersecting catalogue items** from four separate approved summers:
120 Landsat 8/9, nine Landsat 7 records explicitly incompatible with current A01,
and 434 Sentinel-2 L2A optical items. Sentinel tile overlap means item count is not
independent acquisition count. No cloud filter hid low-quality candidates. Every
query/page receipt, original page hash, item digest, platform/version, scene QA
metadata, geometric footprint fraction, advertised assets and compatibility are
recorded. Both catalogues were paginated to exhaustion within explicit bounds.
The previous eight-candidate same-path L9 search was narrower; it was not a
complete inventory of the authorized multi-year window.

Geometric footprint overlap is **not valid AOI coverage**. New QA-valid coverage
is null with reason until native masks are evaluated. Only the original five
scenes have actual verified accepted area. New candidates retain STAC timestamps;
their native timestamp is null unless an actual MTL was read. Four small original
native XMLs were retrieved via the existing anonymous provider signing service;
signed URLs were kept in memory and never persisted. Their checksums and unsigned
source URLs are in the inventory. No new image/QA raster was downloaded or processed.

| Metadata candidate | Native acquisition UTC | Scene cloud % | Reason to investigate / remaining limitation |
| --- | --- | ---: | --- |
| LC09 path160, 2023-08-07 | 2023-08-07T06:46:19.8259600Z | 0.07 | Same sensor/year/path; lowest cloud among three unprocessed dates; native metadata verified; AOI QA/weather/reference unknown |
| LC09 path160, 2023-07-06 | 2023-07-06T06:46:06.7284009Z | 0.68 | Same group and retained annual station coverage; native metadata verified; AOI QA/weather/reference unknown |
| LC09 path160, 2023-07-22 | 2023-07-22T06:46:09.7718760Z | 19.82 | Completes inventory of remaining same-group dates; higher scene cloud is a concern, not an automatic AOI rejection |
| LC08 path160, 2023-06-12 | 2023-06-12T06:46:00.6538920Z | 0.00 | Lowest-cloud chronological L8 metadata example; C2 L2SP supported by A01; mixing sensors is denied by existing A02 pending explicit method review |

Inventory priority uses completeness, same sensor, existing-year meteorological
support, path, native metadata, footprint, scene cloud and chronological identity.
No candidate is selected using temperature, anomaly or hotspot outcome. Other
path161/year candidates remain available; new year, path and sensor introduce
additional comparability questions. [USGS product guidance](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature)
supports evaluating Collection 2 L2SP products; it does not approve their grouping
for this project.

Before thermal processing, decide source/QA policy and whether more dates can
address the intended within-year/sensor estimand. The current authorization covers
real public Landsat/Sentinel acquisition in the exact AOI/window, but no scientific
case yet selects a final candidate group. Discovery and native metadata audits
are complete; bulk raster acquisition would not presently resolve the missing
reference/meteorology decisions. No extra production ingestion was submitted.

## Station and antecedent findings

[Machine weather audit](TH-012-S/targeted-v1/meteorological-completeness.json)
reuses exactly **324 station reports and 840 hourly background values**, plus the
already retained station-history CSV and two 2023 annual gzip archives. It preserves
actual report types, bracket offsets, QC, missing/variable directions, original
coordinates/elevations, daily availability and every annual AA accumulation field.
There is no interpolation, rainfall imputation or new observation retrieval.

| Station | History identity / elevation | Great-circle distance to approved centroid | Annual header positions/elevations | Annual AA groups / summer AA groups |
| --- | --- | ---: | --- | --- |
| 41216099999 | AL BATEEN EXECUTIVE, OMAD; 24.428N/54.458E; 4.9 m | 8.771 km | 24.428/54.458 at5 m (8680 reports); 24.433/54.467 at3 m (2847) and5 m (2) | 28 / **0** |
| 41217099999 | ABU DHABI INTL / ZAYED INTL, OMAA; 24.433N/54.651E; 26.8 m | 25.422 km | 24.433/54.650 at27 m (2884) and16 m (1); 24.433/54.651 at27 m (8873) | 32 / **0** |

History endpoints are 2025-08-24 in the retained CSV, despite 2023 observations;
this is a retained source snapshot, not freshly verified station status. Differences
between annual headers, service positions and history need operator reconciliation.
They can reflect report-source metadata; no relocation is inferred. Instrument
heights, calibration histories, terrain/exposure and urban representativeness remain
null. Airport metadata distance alone does not establish a coastal urban station match.

AA precipitation decoding follows [NOAA ISD documentation, pp.13–14](https://www.ncei.noaa.gov/pub/data/noaa/isd-format-document.pdf):
retain accumulation duration, tenths-of-mm scaling, condition and quality codes,
trace flags and missing sentinels. Only ADD fields before remarks are decoded;
overlapping intervals/duplicate reports are not summed. Annual observations exist
outside summer, but **no AA field supplies rainfall in June–September 2023** at
either station. This does not establish zero rain. No arbitrary antecedent window
was adopted. Full daily availability allows the reviewer to examine any justified
window without downloading these archives again.

The five POWER acquisition-day precipitation series have real hourly model values,
but preceding UTC days are absent. No model zero establishes no earlier rain,
irrigation or surface moisture. [NASA's hourly specification](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/)
clarifies hourly average support and UTC availability; precise radiation bin bounds
and its adequacy for the satellite instant still require a decision. No ERA5
authentication probe was repeated. ERA5/NCM access is conditional on a source
decision, not the only possible remedy and not an engineering dependency.

[Retained antecedent weather support](TH-012-S/targeted-v1/antecedent-weather-support.json)
also exposes all **99 actual acquisition-day reports before the native overpass**
from the existing normalized bundle. Each preserves temperature/dew point, wind,
QC, duplicate/report type and real offset. This is the available same-day support,
not an adopted antecedent duration; preceding-day weather methods remain undecided.
The records can inform coastal/time-of-day review without inventing a breeze phase
or downloading the successful station series again.

For coastal influence, the actual station wind/dew-point brackets and geographic
separation are evidence to review. Missing/variable June20 direction cannot be
replaced by POWER direction to make an otherwise missing station comparison pass.
Sea-breeze phase, urban sheltering, land/sea fetch and spatial gradients remain
unestablished. Additional local observations may be necessary for a claim that
depends on them; no inferred breeze category or coastal-distance caliper is assigned.

## Contemporary reference evidence

[Machine reference audit](TH-012-S/targeted-v1/reference-evidence.json) evaluates
fixed urban-relative, vegetated, non-vegetated, built/impervious, water/coastal-mixed
and genuine matched-nonurban categories separately. It records classification,
temporal suitability, stability/quality gaps and environmental limitations for each.
The 434 optical catalogue items establish availability, not actual accepted classes.

For the original dates the nearest 2023 optical calendar dates are Jun05, Jun20,
Aug24, Sep08 and Sep23. Two intersecting MGRS tiles represent each nearby overpass,
not separate independent observations. The exact offsets and tile cloud/quality
metadata are retained. Jun20/Sep08 optical timestamps are about 27 minutes later than
Landsat; the others differ by about one day. These are diagnostic offsets, with no
approved temporal matching threshold. Scene cloud percentages do not establish
valid reference cells. The previously retained Sep30 NDVI remains one optical date.

[Copernicus SCL documentation](https://sentiwiki.copernicus.eu/web/s2-processing)
supports class4 vegetation, class5 non-vegetated and class6 water as candidate
observations. Class5 cannot separate bare ground/construction from impervious land;
class4 does not establish canopy, irrigation regime or rural/nonurban character.
SCL is a scene classification with errors, not a validated local reference inventory.
The original A01 water exclusion remains. WorldCover2021 stays historical, and
2026 OSM cannot assign 2023 stable surface types.

**No contemporary stable reference has yet been established.** Before processing
additional optical imagery, the reviewer must specify desired surface categories,
temporal alignment/change tests, thermal support, irrigation/wetness handling and
the intended urban-relative versus genuine matched estimand. Stable membership
must be independent of LST outcomes. Genuine matched use also needs actual coastal/
elevation/exposure matching and separate approval; no new rural AOI is authorized.

## Robustness and component agreement

[Classification agreement](TH-012-S/targeted-v1/classification-agreement.json)
reuses the existing sensitivity outputs, without recomputing or replacing A02.
It adds per-cell supported hotspot membership, exact additions/removals, all45
pairwise configuration comparisons and component-to-component intersections/unions.
Classification means membership in components retained by the unchanged method.

| Configuration versus original | Common supported cells | Hotspot members added / removed | Hotspot Jaccard | All-supported-cell agreement | Exactly retained components |
| --- | ---: | ---: | ---: | ---: | ---: |
| Easting low reference | 708 | 3 / 1 | 0.750000 | 99.4350% | 1 |
| Easting high reference | 708 | 5 / 0 | 0.722222 | 99.2938% | 2 |
| Northing low reference | 708 | 0 / 13 | 0.000000 | 98.1638% | 0 |
| Northing high reference | 708 | 47 / 0 | 0.216667 | 93.3616% | 0 |
| Each acquisition omission | 0 | unavailable / unavailable | null | null | no supported comparison |
| Native ≥5 km QA candidate | 0 | unavailable / unavailable | null | null | no supported comparison |

High all-cell agreement partly reflects the many cells outside hotspot components;
it must be read with hotspot overlap and component changes. Membership is sensitive
to reference support. Existing hypothetical ±6 K perturbations remain explicitly
SYNTHETIC stresses, not observed alternative estimates or confidence bounds.

All347 boundary cells remain unknown. Date omission or stricter QA leaves fewer
than five eligible dates and therefore no supported persistence classification.
Such a configuration cannot be interpreted as zero hotspots or zero agreement.
The original sensitivity file's empty-set Jaccard entries are preserved; this
supplement explicitly separates undefined-support comparisons with nulls/reasons.
No threshold, imputation, missingness model or four-date persistence was introduced.
Contemporary surface-category robustness is null because an adequate member
inventory is missing. Agreement is methodology agreement, never statistical
confidence, scientific validation or a reason to select an outcome resembling13cells.

## Required decisions and collection order

1. Owner designates an actual qualified scientific reviewer. Relevant competence:
   urban/coastal climatology and meteorological representativeness; Landsat thermal
   retrieval/QA and surface emissivity; contemporary optical land-cover interpretation;
   spatial/temporal sampling and correlated uncertainty. Multiple reviewers may cover
   these areas. No outside institution is prescribed, and no agent qualification,
   signature or endorsement is invented.
2. Reviewer defines admissible QA, sensor/path/year grouping, weather variables,
   source metadata sufficiency, actual temporal/solar support and intended claim.
   Owner authorization is required for changes to the scientific source method.
3. Decide antecedent variables/window and rainfall versus local moisture/irrigation
   requirements. Only then request the missing series. Archived AA absence means
   NOAA station precipitation alone cannot close the study-summer gap.
4. Decide reference categories, surface distinction/stability evidence and matching
   rules. Only then select/process optical scenes. Additional Landsat can improve
   sampling after QA/meteorology/reference rules justify it; more images alone do
   not close those gaps. Outside-AOI reference collection needs owner scope approval.
5. Reassess actual dates, every within-group pair and complete-link groups under
   the finalized reviewed policy. Record actual approvals with exact source/policy/
   assessment/supplement digests using the existing unsigned checklist as a template.
   If fewer than five qualify or any required evidence remains absent, S stays BLOCKED.

The reviewer checklist remains unchecked. Qualified review is not established as
the only blocker: precipitation/wetness evidence, station metadata, contemporary
surface stability and potentially more QA-qualified dates remain unresolved.
Independent validation and scientific/operational release remain separately gated.
Independent research engineering resumes at TH-016 under ADR0019.

Reproduction, test results, failed probes and preservation checks are recorded in
[targeted execution evidence](TH-012-S-targeted-execution.md).
