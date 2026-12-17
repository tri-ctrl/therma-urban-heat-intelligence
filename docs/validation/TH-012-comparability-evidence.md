> 2026-12-05 owner-authorized roadmap amendment: [ADR 0019](../adr/0019-dual-track-dependencies.md)
> separates engineering eligibility from scientific acceptance. TH-012-E is COMPLETED;
> parent/TH-012-S remain BLOCKED and TH-012-V NOT_PERFORMED. The eligibility statements
> below describe the preserved pre-amendment checkpoint. Scientific conclusions and
> original evidence remain unchanged; current scheduling uses TASK_STATUS.json.

# TH-012 acquisition comparability evidence — 2026-12-05

Status: **evidence recovered; scientific comparability NOT_ESTABLISHED**.
TH-012 BLOCKED; TH-014 ineligible. Review PENDING; independent scientific validation
NOT_PERFORMED. This report adds evidence without rewriting any existing result.
See [root cause and required decisions](TH-012-scientific-blocker.md).

The [machine-readable report](TH-012-comparability-evidence.json) contains complete
acquisition identities, native/published timestamps, solar geometry, source/asset/run
IDs and hashes, actual station report brackets with QC, model hour-label brackets,
provider retrieval receipts and the unchanged published A02 summary. Original raw
bodies and full-day normalized evidence are retained locally under
`.artifacts/TH-012/scientific-blocker`, including rejected HTML responses and actual
CDS error bodies. These are local audit artifacts, not production datasets.

## Preserved study and data

Project `1bdc93b0-c696-5843-8a44-a30d7af9987b`; AOI version
`6862c7ae-8381-586d-9c82-f9b828eeca1c`; geometry SHA-256
`49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124`.
Exact approved Al Reem proposal v1, June–September 2023–2026, EPSG:32640 analysis,
100 m grid. Model request point is the unchanged AOI geometry centroid:
longitude 54.408571066°, latitude 24.492787052°. Nearby station evidence does not
alter the study boundary or define an external reference surface.

Existing exploratory run `25484fa7-e582-47c3-bcff-4f534fb9ff50` is unchanged:
708 five-date cells, 347 null boundary cells, 79.20926791133243% valid persistence
area, three components / 13 cells / 130,000 m². Its result remains EXPLORATORY,
URBAN_RELATIVE, comparability PARTIAL, weather NOT_ESTABLISHED, matched reference
NOT_APPROVED and operationalUse false. The 708 published accepted original LST
cells, 699 accepted NDVI cells, all five thermal source grids and all 5,048 urban
objects remain intact. No original successful job was resubmitted.

## Native acquisition evidence

Each row was recovered from an original MTL whose bytes, size and SHA-256 were
verified against the live catalogue and cross-checked with the retained original
STAC item and published A02 input lineage. All scenes are Landsat 9 OLI/TIRS,
path 160/row 43, native thermal sampling approximately 100 m / delivered pixels
30 m / analysis grid 100 m. Scene cloud percentages are scene metadata, not AOI
cloud coverage. Solar angles are degrees.

| Date | Native scene-center UTC | Asia/Dubai native time | Sun elevation | Sun azimuth | Scene cloud % | Preserved LST run |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 2023-06-04 | 06:46:01.6110179Z | 10:46:01.6110179+04:00 | 68.91092103 | 91.13376915 | 0.00 | edf800ef-1fb8-4516-baee-2f45fef64343 |
| 2023-06-20 | 06:45:53.8289810Z | 10:45:53.8289810+04:00 | 68.33795769 | 88.04213753 | 0.00 | 7203fb8f-b628-4fb0-986a-cfbc98526e46 |
| 2023-08-23 | 06:46:25.5204680Z | 10:46:25.5204680+04:00 | 63.87647023 | 115.69748794 | 0.00 | 93f3ea01-577b-4ab3-975d-b3150747b87d |
| 2023-09-08 | 06:46:35.8612840Z | 10:46:35.8612840+04:00 | 61.29124919 | 127.17977822 | 0.00 | 9836d974-b509-416b-9579-f079f9864cec |
| 2023-09-24 | 06:46:36.6541780Z | 10:46:36.6541780+04:00 | 57.69828580 | 137.44145205 | 0.03 | 6fadf204-63ad-4a37-bb4b-9b21a1456e8b |

Native land-only scene cloud is 0.00% for each row. Four native originals are XML;
September 24 is JSON. All native times retain seven fractional digits. Published
and STAC timestamps have six digits; June 4 loses 0.9 microseconds by truncation,
and the other four have a trailing zero. Comparison explicitly verifies equality
at microsecond precision without claiming the original strings are identical.
The original native strings remain authoritative at their recorded precision.
UTC-to-Dubai conversion uses Asia/Dubai, not local solar time.

| Date | Native MTL SHA-256 |
| --- | --- |
| 2023-06-04 | 2c8c3294ac1d50e580dcd21df6ba4ce52597ca16b50614f2ed9ff979915e1719 |
| 2023-06-20 | 8cb7c02c8c74935808d49207850abc3d320987c47f9d4ebef9a510449a2914a0 |
| 2023-08-23 | 2ef38151dea661c8f312814b1009c3be25535b399548d7f4bc9d33bb6cc839f1 |
| 2023-09-08 | 253310326e9d2d48e3fb3d3199d71cad1da4ea92ce9d162d1bc04b38f8f004c6 |
| 2023-09-24 | 370e8fe6fb9b1b6228a505830734dfd6ef5bcbfad54c9ea6139fd489d70e764e |

The native scene metadata include different solar geometries across summer. There
is no approved scientific rule deciding whether these differences are acceptable.
Clear sky and the same UTC hour do not establish equal acquisition conditions.
USGS documents the metadata and the unrestricted use/citation of Landsat products.
The September 24 catalogue still retains its original provider `proprietary`
licence string; this conflicts with the official Landsat policy and is annotated,
not silently rewritten. [USGS product and metadata documentation](https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products).

## Verified source registry and access results

All access results below are actual observations from this session. A reachable
catalogue is distinguished from a successful numerical data retrieval. Exact
requests, status codes, byte counts, hashes and timestamps are in JSON receipts.

| Candidate / official provider | Temporal coverage and support | Spatial support | Relevant variables | Actual access / requirements | Licence and scientific limitation |
| --- | --- | --- | --- | --- | --- |
| ERA5-Land / ECMWF for Copernicus C3S | 1950–present; hourly; 2023 dates within advertised coverage | Native about 9 km, distributed 0.1° × 0.1° | 2 m temperature/dew point, 10 m u/v wind, downward solar radiation, precipitation | Download page HTTP 200; anonymous POST to official retrieval API returned **401**; no numerical data obtained. Account, personal token and manual dataset terms acceptance required | Current dataset lists CC-BY licence. Background land-model reanalysis, indirectly observation-constrained through ERA5 forcing; not local station observations or 100 m measurements |
| ERA5 / ECMWF for Copernicus C3S | 1940–present; hourly; all five dates covered by advertised archive | Native atmosphere about 31 km, distributed single-level atmosphere 0.25° × 0.25° | Temperature/dew point, wind components, radiation and precipitation | Download page HTTP 200; anonymous numerical retrieval POST **401**; no numerical data obtained. Same account/token/manual terms gate | Current dataset lists CC-BY licence. Coarse model/assimilation fields; coastal land/sea mixing and station differences require review. Selecting it instead of ERA5-Land needs a scientific source decision |
| NASA POWER / NASA Langley, GMAO and CERES | Hourly API 2001–near-real-time; retrieved **all 24 hours of each of the five exact dates** | Meteorology 0.5° latitude × 0.625° longitude; solar 1° × 1°. Returned geometry is a query point, not the source-grid center | T2M, T2MDEW, RH2M, WS10M, WD10M, ALLSKY_SFC_SW_DWN, PRECTOTCORR | **Five valid JSON HTTP 200 responses**; anonymous/no subscription; actual API version v2.10.5; sources MERRA2, SYN1DEG, POWER | Free public NASA data; retain NASA POWER and upstream attribution and applicable NASA notices. Model/assimilation meteorology and satellite-plus-radiative-transfer solar flux; QA flags and exact source-grid center not exposed here. Supplementary candidate, not an approved substitute |
| Direct UAE NCM / UAE National Center of Meteorology | Historical hourly records and requested date/site coverage **not verified directly** | Station points if supplied, siting/footprint to be confirmed | Requested temperature, dew point/RH, wind and height, radiation, precipitation/QC | Public home page HTTP **200**. No historical public API or direct series verified, no partner request sent, no access credentials assumed | Historic data licence, redistribution, instrument metadata and availability need provider confirmation. Public website access is not permission to redistribute historical data |
| NOAA NCEI ISD / NOAA archive of international surface reports | Global archive includes records since 1901; coverage varies by station. History lists both selected stations from 1983 to 2025-08-24; retrieved 2023 station-day observations and both 2023 gzip archives | Station point observations; actual report coordinates/elevations retained. No fixed grid resolution or urban-cell footprint | Air temperature, dew point, reported wind speed/direction; original precipitation groups if present | **Ten valid station-day JSON HTTP 200 responses**, **324 reports**; two valid 2023 gzip archives HTTP 200; station history CSV HTTP 200. Anonymous API access worked | NCEI open-data policy applies; retain NCEI/ISD attribution and international source lineage, no endorsement. Does not confer direct NCM archive rights. Airports outside AOI, uncertain instrument height/siting and duplicate report types require review |
| Native Landsat MTL/STAC / USGS, retained through the authorized provider | Five exact 2023 acquisition instants above | Scene metadata; native thermal about 100 m, no weather-station footprint | Acquisition UTC, sensor/path/row, solar geometry, scene clouds | **Ten retained originals checksum-verified** from existing private local storage; no image download/reprocessing repeated | USGS public Landsat use/citation policy; source metadata licence discrepancy retained. Scene cloud/solar metadata do not measure near-surface weather |

Official references checked: [ERA5-Land dataset](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land),
[ERA5 dataset](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels),
[CDS account/API and manual terms requirements](https://cds.climate.copernicus.eu/how-to-api),
[CDS terms](https://cds.climate.copernicus.eu/disclaimer-privacy),
[POWER hourly API/time standards](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/),
[POWER meteorological source grids](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/),
[POWER solar source grids and limitations](https://power.larc.nasa.gov/docs/methodology/data/sources_fluxes/),
[POWER public service](https://power.larc.nasa.gov/),
[UAE NCM](https://www.ncm.gov.ae/),
[NCEI ISD product and QC description](https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database),
[ISD format, scaling, time and QC definitions](https://www.ncei.noaa.gov/pub/data/noaa/isd-format-document.pdf),
[NCEI open-data policy](https://www.ncei.noaa.gov/sites/g/files/anmtlf171/files/2023-12/NCEI%20PD-10-2-02%20-%20Open%20Data%20Policy%20Signed.pdf).

Two NCEI CSV URLs returned the same 36,822-byte **HTML** migration/landing response
with HTTP 200, SHA-256 `48661c476a2bde160781f149d112592fa9ef719376f181049b351a585491d9a2`.
They were rejected as numerical data. The working service is the official NCEI
`access/services/data/v1` endpoint with `dataset=global-hourly`, exact station/day,
JSON and `includeAttributes=true`. The working annual source is
`pub/data/noaa/2023/{USAF}-99999-2023.gz`. The gzip files are retained source
reconnaissance, not independently validated numerical comparisons with the JSON.
No fabricated provider error or success has been substituted for these results.

## Station evidence at acquisition times

Selected stations: 41216099999 (Al Bateen, OMAD) and 41217099999 (Abu Dhabi
International, OMAA). Station-history coordinates are approximately 24.428/54.458
and 24.433/54.651; actual observation coordinates/elevations are retained per report
and can differ from station history. Station elevation is **not instrument height**.
Instrument heights, calibration/siting history and representativeness for the coastal
AOI remain unknown. No street or grid-cell estimate is inferred.

The following compact table uses only each day's **06:00 UTC FM-12 report**, before
the acquisition, to expose actual source differences. These are not estimates at
06:46, an approved nearest-time choice or an average of duplicate reports. JSON also
includes the distinct 06:00 FM-15 and following 07:00 reports, exact label offsets,
all quality codes and the raw precipitation groups. FM-12 and FM-15 sometimes report
different precision/values at the same time; both are preserved without choosing
one as scientific truth. Source day counts are Bateen 32/32/32/32/32 and Abu Dhabi
34/32/33/32/33. Temperature/dew point units °C; speed m/s; direction degrees from north.

| Date | Bateen air / dew point | Bateen wind speed / direction | Abu Dhabi air / dew point | Abu Dhabi wind speed / direction |
| --- | --- | --- | --- | --- |
| 2023-06-04 | 32.0 / 26.0 | 2.6 / 220 | 32.3 / 23.4 | 4.6 / 160 |
| 2023-06-20 | 38.3 / 17.6 | 1.0 / null (variable/missing direction) | 38.5 / 16.7 | 2.1 / 80 |
| 2023-08-23 | 35.1 / 27.5 | 2.1 / 220 | 37.4 / 24.2 | 3.1 / 170 |
| 2023-09-08 | 35.4 / 19.7 | 6.7 / 140 | 35.6 / 19.9 | 7.7 / 150 |
| 2023-09-24 | 37.4 / 16.3 | 5.7 / 140 | 38.4 / 16.6 | 7.2 / 150 |

These displayed air/dew point/speed values retain provider QC code 1 (passed all
provider checks), which does not approve station representativeness or comparability.
Missing wind direction remains null with its source code/reason. Values with ISD
suspect/erroneous codes 2/3/6/7 are not usable numerical observations in the adapter;
the original encoded value and code are retained for review. Other QC codes remain
explicit, without silently claiming every reported field passed all QC. Station RH
was not derived; dew point is retained directly. Station radiation was not ingested.

## NASA POWER context

All requests explicitly selected UTC; the API otherwise defaults to local solar
time. The five dates supply 5 × 24 × 7 = **840 hourly values**. Full-day normalized
values are persisted, and the machine report shows labels 06:00 and 07:00 with
their offsets around acquisition. Values are hourly means; this audit does not
invent exact averaging bounds or interpolate them into acquisition-instant values.

The following are **06:00 UTC model hour labels**, kept separate from observations.
Solar values preserve the returned Wh/m² unit; no conversion into instantaneous
W/m² or radiation at a 100 m cell is made. Wind direction is degrees from north.

| Date | Air °C | Dew point °C | RH % | Wind m/s | Direction ° | Solar Wh/m² | Precipitation mm/hour |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023-06-04 | 33.19 | 23.18 | 56.27 | 2.98 | 187.1 | 815.40 | 0.00 |
| 2023-06-20 | 36.59 | 20.17 | 40.15 | 1.54 | 251.4 | 758.33 | 0.00 |
| 2023-08-23 | 37.50 | 25.60 | 52.27 | 2.66 | 269.8 | 773.75 | 0.03 |
| 2023-09-08 | 38.08 | 20.02 | 35.68 | 5.49 | 164.9 | 761.28 | 0.00 |
| 2023-09-24 | 38.01 | 19.75 | 35.40 | 5.89 | 175.3 | 637.00 | 0.00 |

Zero here is a reported finite zero, not a replacement for missing data. The POWER
fill sentinel is converted to null with a reason. The small August precipitation
estimate is not an observed rainfall event. No prior-day evidence or approved
antecedent window was acquired, so antecedent wetness/irrigation remains unknown;
the displayed precipitation cannot establish equivalent dry antecedent conditions.

## Comparability and reference assessment

Five unique real dates are verified. Technical grouping is established; scientific
weather grouping remains NOT_ESTABLISHED. The evidence shows different background
temperature, humidity, wind and radiation, but no approved tolerances exist for
declaring those differences acceptable or rejecting scenes. The audit consequently
returns `scientificallyComparableScenes: null` with a policy/review reason. It does
not turn weather availability into five accepted scenes or claim they are proven
incomparable. No pairwise score, new threshold, weighting or matching distance was
invented.

The existing reference has 708 fixed full cells and 100% reference validity on
each scene. Preserved per-scene urban medians are 46.26479148864746,
52.833621978759766, 50.19090461730957, 46.00005340576172 and
44.27741813659668 °C. These are **surface** medians, not station air temperatures.
The reference passes the existing numerical size/coverage checks. Actual current
land-cover, elevation and coastal-distance matching remain unestablished. WorldCover
2021, one-date September 30 NDVI and 2026 OSM cannot silently establish them.
The permitted urban-relative alternative does not imply a matched nonurban SUHI.

Required human decisions are enumerated in the blocker report and machine assessment.
No independent scientific validation or operational approval was obtained.

## Reproduction and verification

The versioned adapter and script capture the existing source manifest and original
bytes, retain immutable HTTP evidence and normalize source observations without
touching production runs. Transfers are bounded to 24 MiB; original MTL parsing is
bounded to 1 MiB; only official allowlisted anonymous HTTPS hosts are permitted and
redirects are rejected. Cached receipts verify bytes before reuse. No credentials
are sent. A failing/invalid source fails closed; it cannot be counted as evidence.

```sh
# Existing bundle, no provider requests or database writes:
python3 scripts/assess_comparability.py --report .artifacts/TH-012/scientific-blocker/offline-replay.json
THERMA_REAL_COMPARABILITY_EVIDENCE=1 python3 -m unittest discover -s tests/integration -p check_comparability_evidence.py -v
```

For a fresh authorized evidence bundle, use the same script with `--capture-sources
--fetch --bundle NEW_DIRECTORY --report NEW_REPORT`. The script captures retained
local originals and the fifteen station/model responses. Ancillary access probes
are preserved separately: exact GETs and the two anonymous CDS POST requests/bodies
are in this report's retrieval receipts; their errors are not numerical datasets.
No authenticated CDS retrieval was attempted after the actual 401 responses.

Final test checkpoint: new unit **10/10**, native worker/science **75/75**, real
offline integration **3/3** (final 0.292 s); exact commands and retained initial
failures are in the blocker report. The earlier TH-013 browser **27/27** result is
preserved prior evidence; UI was not changed or rerun here.

Final JSON report: 108,262 bytes, SHA-256
`8afdaa683c3f3358d83f5d8521125b34a7f347c5d4d0729bb247b3257ad19ba4`.
It contains 27 actual request receipts, including initial probes/duplicate checks;
these are not 27 independent scientific observations. Offline replay is byte-for-byte
identical. Retained source snapshot SHA-256:
`e2ab9679305c601e9cc6b5379c5ee0a424e645ac60a3f15c82729881003ab8d8`.
Full-day normalized evidence SHA-256:
`b79298c3b4a867fd5a0cb453b34bfd99c3a9ebc3d3dbf5b07968859bad756afc`.

Preservation SQL before/after equality passed for all V1–V9 migration checksums,
thermal/vegetation rows (`15261278f5f850a52fdee715163acccf`), hotspot cells
(`e19fee365c95f7420c48f33b7d5e6f37`), hotspot components
(`c4c9c2484b06a2726c39abaa1e1d9c9e`), acquired assets
(`5de6c06d891ee0179c60527648f3f63c`) and approvals
(`725eb54b70aea8485d8e2c65f96d99d2`). The 5,048 urban object rows retain hash
`c418c0f5950cac8203fef7fc53bfc229`. These MD5 values are exact database-row
comparison fingerprints, not replacements for the original artifact SHA-256.
Zero active jobs; all nine development services healthy; no runtime restart or
volume deletion. `make check` passed eight repository tests and Compose validation;
`make smoke` passed native ARM64 readiness and signed S3 probe checks. Contract
freshness, exact AOI approval verification, prototype/storage-config preservation,
diff checks and explicit whitespace checks on new files passed.
