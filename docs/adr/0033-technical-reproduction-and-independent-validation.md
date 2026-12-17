# ADR 0033 — Separate reproducibility checks from independent validation

Date: 2026-12-06. TH-025 engineering under ADR0019.

Read-only validation metadata links the actual selected profile, source provenance,
available published manifests and unmet scientific gates. It performs no new source
processing and makes no claim to have executed a benchmark or independent comparison.
Real matched sample size, bias, MAE and RMSE remain null with explicit reasons.
Source labels, software tests and client assertions cannot promote acceptance.

The opt-in retained-data harness separately streams four existing local immutable
manifest objects (maximum614400bytes each), compares actual SHA256/size/JSON with
the original stored publication, and verifies repeated API responses are identical.
It downloads no remote imagery or acquisition inventory, modifies no source/run and
does not rerun completed algorithms. Existing math/QA/spatial fixtures and recorded
native-source reproduction remain regression evidence. This verifies technical
identity/repeatability, not independent physical accuracy.

Suitable time/footprint/QA-matched independent LST or surface radiometer references,
shadow comparisons and corresponding exposure/impact evidence are unavailable.
Air temperature is not an LST reference; proposed accuracy targets are unachieved.
Independent validation remains NOT_PERFORMED, qualified review/comparability unmet
and restricted release disabled. The React panel preserves these distinctions and
links all current lineage and required references.
