# TH-012-S sensitivity analysis

**UNPUBLISHED_RESEARCH_CANDIDATES — no scientific acceptance.** The original published A02 result is retained. Machine results: [baseline/reference/weather](TH-012-S/sensitivity-analysis.json), [native QA](TH-012-S/native-qa-assessment.json). R1–R9/U1–U3 refer to the [verified protocol references](../science/THERMA_COMPARABILITY_PROTOCOL.md).

## Design and threshold rationale

The unchanged A02 result is reproduced first from five checksum-verified source grids, including exact cells, scenes, reference, components and config. Sensitivity uses the same approved AOI/grid and original missing-value support. No parameter is selected because it increases hotspot detection or closes a task.

The only additional literature-motivated QA cutoff tested is ≥5 km cloud distance, compared with the inherited ≥1 km. R7 studies Landsat 7 cloud-distance and transmission-dependent error; 5 km is a published distance-bin boundary. The result does not validate Landsat 9 coastal land accuracy, does not transfer the original transmission condition, and is **not a recommended production threshold**. The inherited ST_QA≤3 K, native valid fraction≥0.7 and exclusion of mixed AOI boundary remain fixed.

No applicable universal numerical weather tolerance was verified. Accordingly weather policy limits remain null. The analysis enumerates every observed finite pair-distance breakpoint in each candidate dimension separately. This exhaustive empirical diagnostic does not purport to be a literature-supported acceptance range and does not combine dimensions into an approved rule.

Spatial reference halves are fixed using the observed median easting/northing, with no search over temperature outcomes. Date omission preserves the original minimum of five. Hypothetical ±6 K anomaly perturbations are twice the inherited 3 K native QA ceiling, with opposite retrieval/reference shifts; ST_QA does not bound real error, so these are stress scenarios, not confidence limits or accuracy estimates.

## Native QA coverage and acquisition exclusion

| Acquisition | Baseline accepted cells | Candidate ≥5 km accepted cells | Candidate AOI area % | Inherited ≥70% scene coverage |
| --- | ---: | ---: | ---: | --- |
| 20230604 | 708 | 290 | 32.444474 | FAIL |
| 20230620 | 708 | 322 | 36.024554 | FAIL |
| 20230823 | 708 | 708 | 79.209268 | PASS |
| 20230908 | 708 | 708 | 79.209268 | PASS |
| 20230924 | 708 | 708 | 79.209268 | PASS |

The June scenes fail the scene-level coverage check even though some native/grid pixels remain valid. This is not a conclusion drawn from 0% scene cloud metadata. At most three dates remain eligible in this candidate; per-cell usable counts cannot reach five. All persistence values are null with insufficient-observation reasons, accepted persistence area is 0%, and components are unavailable/empty. Empty components in an insufficient-sample calculation do not establish absence of persistent heat.

Native analysis streamed and SHA-256 verified all 30 existing originals (511,893,730 bytes), then ran the existing versioned A01 algorithm with the new candidate config into a separate local directory. Offline integration independently recomputed the candidate grids from those originals and compared their exact JSON hashes and summaries. No ingestion, successful production LST/A02 run or published result was replaced.

## Date and reference sensitivity

| Scenario | Reference cells | Dates | Cells with persistence | Valid AOI % | Components / member cells | Membership Jaccard vs original | Changed persistence cells | Max absolute ΔP |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| UNCHANGED_A02_REPRODUCTION | 708 | 5 | 708 | 79.209268 | 3 / 13 | 1.000 | 0 | 0.000 |
| LEAVE_OUT_2023-06-04 | 708 | 4 | 0 | 0.000000 | 0 / 0 | 0.000 | 708 | null |
| LEAVE_OUT_2023-06-20 | 708 | 4 | 0 | 0.000000 | 0 / 0 | 0.000 | 708 | null |
| LEAVE_OUT_2023-08-23 | 708 | 4 | 0 | 0.000000 | 0 / 0 | 0.000 | 708 | null |
| LEAVE_OUT_2023-09-08 | 708 | 4 | 0 | 0.000000 | 0 / 0 | 0.000 | 708 | null |
| LEAVE_OUT_2023-09-24 | 708 | 4 | 0 | 0.000000 | 0 / 0 | 0.000 | 708 | null |
| REFERENCE_EASTING_LOW | 357 | 5 | 708 | 79.209268 | 3 / 15 | 0.750 | 38 | 0.400 |
| REFERENCE_EASTING_HIGH | 351 | 5 | 708 | 79.209268 | 4 / 18 | 0.722 | 23 | 0.200 |
| REFERENCE_NORTHING_LOW | 375 | 5 | 708 | 79.209268 | 0 / 0 | 0.000 | 96 | 0.800 |
| REFERENCE_NORTHING_HIGH | 333 | 5 | 708 | 79.209268 | 4 / 60 | 0.217 | 128 | 0.800 |

Baseline: 708 cells have five dates, 347 retain zero valid observations/null persistence. Every leave-one-date-out case has at most four usable dates and therefore no eligible persistence; it does not estimate a four-date alternative. Reference halves retain the same 708 target-cell support and five dates, but detected component membership spans 0–60 cells. The largest reference changes affect 128 cell persistence values, with maximum |ΔP|=0.8. Reference choice is therefore material to hotspot interpretation. These alternative spatial medians are not matched references and are not offered as replacements.

Exact reference medians, per-cell persistence values, component memberships and clipped-area support are retained in machine results. Jaccard measures the union of retained component cells; it is not a statistical stability probability or a guarantee that component identities agree.

## Weather diagnostic breakpoints

| Dimension | Observed breakpoint range | Unit | Largest subset at most permissive observed breakpoint | Five-date persistence possible in this one-factor diagnostic? |
| --- | --- | --- | ---: | --- |
| airTemperatureDifference | 3.400–9.000 | degree_Celsius | 5 | Only at sufficiently permissive limits; not approved |
| dewPointDifference | 2.000–12.000 | degree_Celsius | 5 | Only at sufficiently permissive limits; not approved |
| shortwaveDifference | 98.870–269.220 | Wh/m^2 | 5 | Only at sufficiently permissive limits; not approved |
| solarElevationDifference | 0.573–11.213 | degree | 5 | Only at sufficiently permissive limits; not approved |
| windDirectionDifference | 20.000–90.000 | degree | 4 | No; missing direction evidence prevents full group |
| windSpeedDifference | 1.600–6.200 | m/s | 5 | Only at sufficiently permissive limits; not approved |

Each diagnostic varies one dimension and ignores the others. Passing any such graph does not establish multi-variable comparability, station representativeness, antecedent equivalence or stable reference surfaces. Finite breakpoint values are reported to three decimals only here; exact floating-point values and all maximal complete-link subsets are in JSON. Unknown wind directions on June 20 prevent a full five-date direction graph even at the largest finite breakpoint; missing evidence is never treated as angular agreement.

Whenever a diagnostic group contains fewer than five dates, eligible persistence support is zero under the unchanged rule. Whenever all five are retained, the unchanged reference/QA/config reproduces the same 708 target cells and baseline persistence/components; only the diagnostic inclusion graph changes. This avoids inventing persistence for undersampled groups.

## Retrieval/reference perturbation stress

| Hypothetical anomaly shift K | Components | Member cells | Changed persistence cells |
| ---: | ---: | ---: | ---: |
| -6 | 0 | 0 | 109 |
| 6 | 4 | 623 | 678 |

The wide response demonstrates that retrieval/reference uncertainty cannot be dismissed relative to a 3 K anomaly threshold. It does not supply an actual error distribution; shared atmospheric/emissivity errors can correlate target and reference. The original date-bootstrap intervals describe resampling of five observed dates only. No total propagated uncertainty, local independent validation metric or long-term climatic frequency is claimed.

## Scientific interpretation and limits

Under the existing exploratory choices, 13 cells form three components. Under the proposed stricter cloud-distance candidate there are insufficient observations for persistence, and under different spatial reference support the hotspot component membership changes substantially. These findings argue for explicit review of QA, reference definition and intended claims. They do not justify selecting the least restrictive cutoff or hottest reference outcome.

Contemporary nonurban reference sensitivity cannot be computed from the retained historical cover/one-date NDVI/current OSM alone. A real matched inventory, elevation/coastal covariates and approval remain missing. No artificial surface class, control, additional scene or validation measurement was created.

Reproduce offline with the commands in [review package](TH-012-S-review-package.md). All candidate outputs remain separate from the immutable published result.
