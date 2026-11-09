# exp-v1b (post-hoc B1 Presidio addition) — `challenge` (300 prompts)

B1 was listed as not run in the exp-v1 plan; it was added afterwards with a fixed, untuned configuration (presidio-analyzer 2.2.366, spaCy en_core_web_sm 3.8.0, language "en"; enabled entities: EMAIL_ADDRESS, LOCATION, PERSON, PHONE_NUMBER). Presidio has no Hindi model: S2/S4 results reflect a coverage limitation. LOCATION is mapped to ADDRESS. Synthetic data only.

| Method | P | R | F1 | Entity leakage % | False redaction % | p50 ms |
|---|---|---|---|---|---|---|
| B1 | 34.4 | 20.9 | 26.0 | 69.2 | 55.0 | 10.63 |
| B2 | 100.0 | 52.3 | 68.7 | 47.7 | 0.0 | (see exp-v1 table) |
| B4 | 71.6 | 67.9 | 69.7 | 32.1 | 16.7 | (see exp-v1 table) |

| Paired (family bootstrap 95% CI) | ΔF1 (pts) | ΔEntity leakage (pts) |
|---|---|---|
| B4-B1 | +19.5 to +68.8 | -60.8 to -9.9 |
| B2-B1 | +3.6 to +78.8 | -56.7 to +19.0 |

| B1 by slice | S1 | S2 | S3 | S4 |
|---|---|---|---|---|
| recall / leakage % | 38.2 / 54.5 | 9.7 / 78.8 | 29.1 / 61.2 | 6.7 / 82.4 |
