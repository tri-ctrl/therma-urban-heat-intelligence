# TH-012-S acquisition assessment

**Status: PENDING_REVIEW. Proposed outcomes: INSUFFICIENT_EVIDENCE for all ten pairs.**

All automatable evidence extraction uses retained real sources. No scientific approval or independent validation is claimed. The [protocol](../science/THERMA_COMPARABILITY_PROTOCOL.md), [review package](TH-012-S-review-package.md) and [complete machine report](TH-012-S/acquisition-assessment.json) are the review inputs. Original TH-012 acceptance is unchanged.

## Recovery and provenance

Five native MTL/STAC identities, five checksum-verified published LST grids, 324 NOAA ISD source reports and 840 NASA POWER hourly values were reproduced. All ten small native metadata originals and 30 existing native thermal/QA/MTL originals were retained and checksum-verified. Private storage reads reused 511,893,730 bytes; no provider ingestion was repeated. Existing run IDs, QA masks, scale, units, native sampling and null reasons remain intact.

Draft policy SHA-256: `0a32a8e0541c2fd2fd460456886cb147f20f050c6c5d42013da5869239b127c5`. Assessment evidence SHA-256: `55f6a2207c0eebcfe22cd90d6fd291537004faf00905c1cf3f703476906cd26e`. Original report bytes remain unchanged; normalized evidence SHA-256 `b79298c3b4a867fd5a0cb453b34bfd99c3a9ebc3d3dbf5b07968859bad756afc`; source snapshot SHA-256 `e2ab9679305c601e9cc6b5379c5ee0a424e645ac60a3f15c82729881003ab8d8`. Exact source/MTL/STAC/grid hashes and real bracket reports are in the machine report, not reconstructed from this rounded table.

All scenes: Landsat 9 OLI/TIRS, Collection 2 L2SP, path 160/row 43; native thermal approximately 100 m, delivery 30 m, analysis 100 m. The exact approved Al Reem v1 grid has 1,055 cells. Every baseline scene has 708 accepted cells, 347 null MIXED_AOI_BOUNDARY cells, and 79.20926791133243% accepted AOI area. Fixed reference membership is 708 cells with 100% reference validity; physical temporal stability and nonurban matching are unestablished.

## Five acquisition profiles

| Date | Native acquisition UTC | Dubai time | Sun elevation / azimuth ° | Scene cloud % | Median observed LST °C |
| --- | --- | --- | --- | ---: | ---: |
| 2023-06-04 | 2023-06-04T06:46:01.6110179Z | 2023-06-04T10:46:01.6110179+04:00 | 68.91092103 / 91.13376915 | 0.00 | 46.26479 |
| 2023-06-20 | 2023-06-20T06:45:53.8289810Z | 2023-06-20T10:45:53.8289810+04:00 | 68.33795769 / 88.04213753 | 0.00 | 52.83362 |
| 2023-08-23 | 2023-08-23T06:46:25.5204680Z | 2023-08-23T10:46:25.5204680+04:00 | 63.87647023 / 115.69748794 | 0.00 | 50.19090 |
| 2023-09-08 | 2023-09-08T06:46:35.8612840Z | 2023-09-08T10:46:35.8612840+04:00 | 61.29124919 / 127.17977822 | 0.00 | 46.00005 |
| 2023-09-24 | 2023-09-24T06:46:36.6541780Z | 2023-09-24T10:46:36.6541780+04:00 | 57.69828580 / 137.44145205 | 0.03 | 44.27742 |

### 2023-06-04

Scene `LC09_L2SP_160043_20230604_02_T1`. Acquisition run `6d955e18-43b1-4977-ac80-9a106370deec`; LST run `edf800ef-1fb8-4516-baee-2f45fef64343`; original MTL asset `57faa46c-e3a6-40d0-a940-c3d5c88cedcd` (mtl.xml); grid SHA-256 `85c5b470bdfe48164675ade031159d66451806b7d281801095ab942bc5b36537`. Native time is preserved at seven fractional digits. LST min/median/max: 38.8761 / 46.2648 / 50.7431 °C.

| Station | Day reports | Actual bracket offsets s | Air °C envelope | Dew point °C envelope | Wind m/s envelope | Directions ° |
| --- | ---: | --- | --- | --- | --- | --- |
| 41216099999 | 32 | -2761.611, 838.389 | 32.000–34.000 | 24.000–26.000 | 2.600–2.600 | [220.0] |
| 41217099999 | 34 | -2761.611, 838.389 | 32.000–35.000 | 21.000–23.400 | 4.600–4.600 | [160.0, 190.0] |

POWER overpass-adjacent **06:00/07:00 UTC hour labels**, without interpolation: T2M=33.190,34.390 C; T2MDEW=23.180,22.750 C; RH2M=56.270,51.730 %; WS10M=2.980,2.540 m/s; WD10M=187.100,196.200 Degrees; ALLSKY_SFC_SW_DWN=815.400,906.220 Wh/m^2; PRECTOTCORR=0.000,0.000 mm/hour.

Proposed acquisition status: **INSUFFICIENT_EVIDENCE; authoritative PENDING_REVIEW**. Missing source admissibility/representativeness, approved time/weather/solar/antecedent rules, physical reference stability and qualified uncertainty decisions. Any genuine matched nonurban inference also lacks contemporary land-cover/elevation/coastal matching and approval. No date is accepted or rejected scientifically from the diagnostic envelopes alone.

### 2023-06-20

Scene `LC09_L2SP_160043_20230620_02_T1`. Acquisition run `edb12bc0-c76f-4f08-870e-cdb84c750c64`; LST run `7203fb8f-b628-4fb0-986a-cfbc98526e46`; original MTL asset `195a9480-7d0e-4965-8d4e-10e87c9d552c` (mtl.xml); grid SHA-256 `3fccd35ab5a2e4a1efb89255c394c5b4d60fbd4bdb7966732cc2f6291be2812c`. Native time is preserved at seven fractional digits. LST min/median/max: 44.7699 / 52.8336 / 59.3871 °C.

| Station | Day reports | Actual bracket offsets s | Air °C envelope | Dew point °C envelope | Wind m/s envelope | Directions ° |
| --- | ---: | --- | --- | --- | --- | --- |
| 41216099999 | 32 | -2753.829, 846.171 | 38.000–41.000 | 16.000–18.000 | 1.000–1.000 | null |
| 41217099999 | 32 | -2753.829, 846.171 | 38.500–41.000 | 16.000–17.000 | 1.500–2.100 | [30.0, 80.0] |

POWER overpass-adjacent **06:00/07:00 UTC hour labels**, without interpolation: T2M=36.590,37.370 C; T2MDEW=20.170,20.220 C; RH2M=40.150,38.740 %; WS10M=1.540,2.050 m/s; WD10M=251.400,263.000 Degrees; ALLSKY_SFC_SW_DWN=758.330,860.150 Wh/m^2; PRECTOTCORR=0.000,0.000 mm/hour.

Proposed acquisition status: **INSUFFICIENT_EVIDENCE; authoritative PENDING_REVIEW**. Missing source admissibility/representativeness, approved time/weather/solar/antecedent rules, physical reference stability and qualified uncertainty decisions. Any genuine matched nonurban inference also lacks contemporary land-cover/elevation/coastal matching and approval. No date is accepted or rejected scientifically from the diagnostic envelopes alone.

### 2023-08-23

Scene `LC09_L2SP_160043_20230823_02_T1`. Acquisition run `4d408b54-fb77-466a-9017-12670b9eb751`; LST run `93f3ea01-577b-4ab3-975d-b3150747b87d`; original MTL asset `d790b5a8-122b-4b79-9ba0-ffb3ee523dcf` (mtl.xml); grid SHA-256 `9e0fa4141d8496b448ecc9bb102a6a805f4e653221f725407e1d5ae622fb0379`. Native time is preserved at seven fractional digits. LST min/median/max: 43.1799 / 50.1909 / 54.1779 °C.

| Station | Day reports | Actual bracket offsets s | Air °C envelope | Dew point °C envelope | Wind m/s envelope | Directions ° |
| --- | ---: | --- | --- | --- | --- | --- |
| 41216099999 | 32 | -2785.520, 814.480 | 35.000–37.000 | 25.000–28.000 | 2.100–2.600 | [220.0, 230.0] |
| 41217099999 | 33 | -2785.520, 814.480 | 37.000–39.000 | 21.000–24.200 | 2.600–3.100 | [160.0, 170.0] |

POWER overpass-adjacent **06:00/07:00 UTC hour labels**, without interpolation: T2M=37.500,38.300 C; T2MDEW=25.600,24.860 C; RH2M=52.270,49.050 %; WS10M=2.660,3.480 m/s; WD10M=269.800,290.400 Degrees; ALLSKY_SFC_SW_DWN=773.750,871.050 Wh/m^2; PRECTOTCORR=0.030,0.030 mm/hour.

Proposed acquisition status: **INSUFFICIENT_EVIDENCE; authoritative PENDING_REVIEW**. Missing source admissibility/representativeness, approved time/weather/solar/antecedent rules, physical reference stability and qualified uncertainty decisions. Any genuine matched nonurban inference also lacks contemporary land-cover/elevation/coastal matching and approval. No date is accepted or rejected scientifically from the diagnostic envelopes alone.

### 2023-09-08

Scene `LC09_L2SP_160043_20230908_02_T1`. Acquisition run `8d727603-737a-4401-bad1-20a489aeacb8`; LST run `9836d974-b509-416b-9579-f079f9864cec`; original MTL asset `7176a1f2-a888-4472-a901-88575aeff4db` (mtl.xml); grid SHA-256 `095b4ae2ff0aca73ce6390bf86bbd004a4dbfe2278f662f747cafe3cb7aab306`. Native time is preserved at seven fractional digits. LST min/median/max: 39.3084 / 46.0001 / 50.5008 °C.

| Station | Day reports | Actual bracket offsets s | Air °C envelope | Dew point °C envelope | Wind m/s envelope | Directions ° |
| --- | ---: | --- | --- | --- | --- | --- |
| 41216099999 | 32 | -2795.861, 804.139 | 35.000–37.000 | 19.000–20.000 | 6.200–6.700 | [140.0] |
| 41217099999 | 32 | -2795.861, 804.139 | 35.600–38.000 | 19.900–20.000 | 6.700–7.700 | [150.0, 170.0] |

POWER overpass-adjacent **06:00/07:00 UTC hour labels**, without interpolation: T2M=38.080,39.010 C; T2MDEW=20.020,20.360 C; RH2M=35.680,34.660 %; WS10M=5.490,4.010 m/s; WD10M=164.900,168.500 Degrees; ALLSKY_SFC_SW_DWN=761.280,849.050 Wh/m^2; PRECTOTCORR=0.000,0.000 mm/hour.

Proposed acquisition status: **INSUFFICIENT_EVIDENCE; authoritative PENDING_REVIEW**. Missing source admissibility/representativeness, approved time/weather/solar/antecedent rules, physical reference stability and qualified uncertainty decisions. Any genuine matched nonurban inference also lacks contemporary land-cover/elevation/coastal matching and approval. No date is accepted or rejected scientifically from the diagnostic envelopes alone.

### 2023-09-24

Scene `LC09_L2SP_160043_20230924_02_T1`. Acquisition run `a00b8a5a-3ebd-48eb-8d69-9b16037fa496`; LST run `6fadf204-63ad-4a37-bb4b-9b21a1456e8b`; original MTL asset `9a3a8323-ea69-43c8-8a60-e0b9f780febc` (mtl.json); grid SHA-256 `7f9a08b8737a9598777825cf8a72f010ca165030fecc0a45bbb9313ad53d7332`. Native time is preserved at seven fractional digits. LST min/median/max: 38.2637 / 44.2774 / 48.1526 °C.

| Station | Day reports | Actual bracket offsets s | Air °C envelope | Dew point °C envelope | Wind m/s envelope | Directions ° |
| --- | ---: | --- | --- | --- | --- | --- |
| 41216099999 | 32 | -2796.654, 803.346 | 37.000–39.000 | 16.000–16.300 | 4.600–5.700 | [140.0, 150.0] |
| 41217099999 | 33 | -2796.654, 803.346 | 38.000–40.000 | 16.000–17.000 | 6.200–7.200 | [150.0, 160.0] |

POWER overpass-adjacent **06:00/07:00 UTC hour labels**, without interpolation: T2M=38.010,38.910 C; T2MDEW=19.750,20.210 C; RH2M=35.400,34.700 %; WS10M=5.890,4.990 m/s; WD10M=175.300,192.400 Degrees; ALLSKY_SFC_SW_DWN=637.000,793.670 Wh/m^2; PRECTOTCORR=0.000,0.000 mm/hour.

Proposed acquisition status: **INSUFFICIENT_EVIDENCE; authoritative PENDING_REVIEW**. Missing source admissibility/representativeness, approved time/weather/solar/antecedent rules, physical reference stability and qualified uncertainty decisions. Any genuine matched nonurban inference also lacks contemporary land-cover/elevation/coastal matching and approval. No date is accepted or rejected scientifically from the diagnostic envelopes alone.

## Pairwise comparability matrix

IE = candidate INSUFFICIENT_EVIDENCE; authoritative result for every IE entry is PENDING_REVIEW. Diagonal is not evaluated. All unique pairs are assessed exactly once.

| Date | Jun 04 | Jun 20 | Aug 23 | Sep 08 | Sep 24 |
| --- | --- | --- | --- | --- | --- |
| Jun 04 | — | IE | IE | IE | IE |
| Jun 20 | IE | — | IE | IE | IE |
| Aug 23 | IE | IE | — | IE | IE |
| Sep 08 | IE | IE | IE | — | IE |
| Sep 24 | IE | IE | IE | IE | — |

The numerical diagnostics below are conservative bracket-envelope differences, taking the larger within-station pair difference across the two stations. They are **not simultaneous overpass weather estimates**. Radiation compares POWER hourly labels, not instantaneous flux. A missing direction in either station remains null; it is not 0° agreement.

| Pair | Clock Δ s | Sun elevation Δ ° | Air envelope Δ °C | Dew envelope Δ °C | Wind envelope Δ m/s | Direction Δ ° | Radiation Δ Wh/m² | Proposed outcome |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2023-06-04 / 2023-06-20 | 7.782 | 0.573 | 9.000 | 10.000 | 3.100 | null | 147.890 | IE |
| 2023-06-04 / 2023-08-23 | 23.909 | 5.034 | 7.000 | 4.000 | 2.000 | 30.000 | 132.470 | IE |
| 2023-06-04 / 2023-09-08 | 34.250 | 7.620 | 6.000 | 7.000 | 4.100 | 80.000 | 144.940 | IE |
| 2023-06-04 / 2023-09-24 | 35.043 | 11.213 | 8.000 | 10.000 | 3.100 | 80.000 | 269.220 | IE |
| 2023-06-20 / 2023-08-23 | 31.691 | 4.461 | 6.000 | 12.000 | 1.600 | null | 112.720 | IE |
| 2023-06-20 / 2023-09-08 | 42.032 | 7.047 | 6.000 | 4.000 | 6.200 | null | 98.870 | IE |
| 2023-06-20 / 2023-09-24 | 42.825 | 10.640 | 4.000 | 2.000 | 5.700 | null | 223.150 | IE |
| 2023-08-23 / 2023-09-08 | 10.341 | 2.585 | 3.400 | 9.000 | 5.100 | 90.000 | 109.770 | IE |
| 2023-08-23 / 2023-09-24 | 11.134 | 6.178 | 4.000 | 12.000 | 4.600 | 90.000 | 234.050 | IE |
| 2023-09-08 / 2023-09-24 | 0.793 | 3.593 | 4.400 | 4.000 | 2.100 | 20.000 | 212.050 | IE |

The only baseline numerical prefilters currently pass: same sensor/product/grid, clock span, scene coverage and reference size/validity. Scientific source decisions, weather tolerances and required context remain unresolved. Failure to establish comparability is not proof that all pairs are physically incomparable.

## Subsets, exclusions and uncertainty

No scientifically accepted subset can be established under this incomplete DRAFT policy. The approved-subset and scientifically-comparable-scene fields are null with reasons. Complete-link analysis requires every within-subset pair; transitive chains are not accepted. A subset containing fewer than five dates cannot close original TH-012 acceptance.

The separate native-QA candidate at cloud distance ≥5 km retains scene coverage above the inherited 70% check only for August 23, September 8 and September 24. June 4 has 290 accepted cells / 32.444474% AOI, June 20 has 322 / 36.024554%. These dates are excluded by that **candidate technical coverage configuration**, not scientifically rejected. The other three retain 708 / 79.209268%; weather and reference evidence still require review. With only three eligible dates, persistence remains null in every cell.

Solar elevation changes by 11.212635° across the five dates despite clock-time span of only 42.825197 s. Station envelopes and background forcing vary. No verified publication establishes an Al Reem tolerance that would certify these differences as acceptable. Five dates in one summer cannot establish long-term persistence; station air observations cannot validate LST.

## Genuinely missing evidence

- Qualified decisions on admissible sources, station siting/instrument heights and coastal representativeness; actual metadata sufficient for the chosen claim is not established.
- Justified weather/solar and temporal support criteria, and an antecedent-condition variable/window with evidence or an explicitly justified limited-claim decision.
- Contemporary surface-stability evidence for the reference; genuine matched nonurban use additionally needs member inventory, land-cover/elevation/coastal matching and separate approval.
- Actual acquisition/pair/group review. If a defensible policy rejects dates, more qualifying observations will be needed to retain the original five-date requirement.
- ERA5-Land credentials/licensed export or direct NCM evidence only if the reviewed method requires them. No credentials were accessed or requested here.

**Qualified review is not proven to be the only remaining blocker.** Evidence adequacy is unresolved, and the 5 km sensitivity already demonstrates a possible fewer-than-five outcome. Independent validation remains NOT_PERFORMED and is a separate release gate.

Reproduction and test commands: [review package](TH-012-S-review-package.md).
