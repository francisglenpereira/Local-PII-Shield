# exp-v1b (post-hoc B1 Presidio addition) — `test` (2040 prompts)

B1 was listed as not run in the exp-v1 plan; it was added afterwards with a fixed, untuned configuration (presidio-analyzer 2.2.366, spaCy en_core_web_sm 3.8.0, language "en"; enabled entities: EMAIL_ADDRESS, LOCATION, PERSON, PHONE_NUMBER). Presidio has no Hindi model: S2/S4 results reflect a coverage limitation. LOCATION is mapped to ADDRESS. Synthetic data only.

| Method | P | R | F1 | Entity leakage % | False redaction % | p50 ms |
|---|---|---|---|---|---|---|
| B1 | 41.1 | 27.9 | 33.2 | 62.9 | 51.1 | 9.64 |
| B2 | 97.1 | 45.8 | 62.3 | 54.2 | 0.0 | (see exp-v1 table) |
| B4 | 73.0 | 65.6 | 69.1 | 34.0 | 31.4 | (see exp-v1 table) |

| Paired (family bootstrap 95% CI) | ΔF1 (pts) | ΔEntity leakage (pts) |
|---|---|---|
| B4-B1 | +23.4 to +47.9 | -41.2 to -15.7 |
| B2-B1 | +9.6 to +46.3 | -26.6 to +9.9 |

| B1 by slice | S1 | S2 | S3 | S4 |
|---|---|---|---|---|
| recall / leakage % | 44.3 / 47.8 | 15.1 / 76.9 | 36.7 / 48.5 | 15.4 / 78.3 |
