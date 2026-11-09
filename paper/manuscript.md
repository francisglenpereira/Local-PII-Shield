# Local-First Hybrid PII Detection and Sanitization for English, Hindi and Code-Mixed AI Prompts

*Draft v0.1 (2026-11-09). Not submitted. Contribution framing, venue and author list await advisor approval. All numbers come from `paper/tables/exp-v1_*.md` (synthetic data, one laptop).*

## Abstract
People paste personal data into prompts for remote AI assistants. We build a local, human-in-the-loop tool that proposes personal-data spans in English, Devanagari Hindi, Romanized Hindi (Hinglish) and mixed-script prompts, lets the user correct them, and replaces accepted spans with placeholders without sending text off the machine. We compare naive regexes (B0), context-aware rules (B2), a multilingual GLiNER model on CPU (B3), and a deterministic rules+model hybrid (B4) on a synthetic, family-split benchmark of 2,040 test prompts and a separately templated 300-prompt challenge set. On the test split, the hybrid reduces entity leakage relative to rules alone from 54.2% to 34.0% (paired family-bootstrap 95% CI of the difference: −28.6 to −11.6 points) at the cost of falsely redacting 31.4% of PII-free prompts (rules: 0%). The model contributes little on Devanagari text (recall 9.5–13.2%), and both components fail on addresses. Results are limited to synthetic templates and are not evidence of protection on real prompts.

## 1. Introduction
Scope: four language slices (S1 English, S2 Hindi-Devanagari, S3 Hinglish, S4 mixed script) and six labels (PERSON, EMAIL, PHONE, ADDRESS, POSTAL_CODE, ID_LIKE). We do not claim complete removal of personal data; the tool is a review aid.

## 2. Related work
REDACT (Vats et al., EMNLP 2026 Industry) is a synthetic multilingual PII benchmark (25 languages, code-switching as a generation axis) that evaluates Presidio and GLiNER among others. PII-Bench (Shen et al., ACL 2026) evaluates query-aware PII masking. Our work does not propose a new benchmark at that scale; it studies a local hybrid with human review for Hindi/Hinglish/mixed-script prompts with Indian-format identifiers. *[TODO: ≥13 further papers personally read — `docs/LITERATURE_MATRIX.md`.]*

## 3. Research questions
RQ1: How do detection and leakage vary across S1–S4 for local methods? RQ2: Does the hybrid reduce leakage relative to each component, and at what precision, false-redaction and latency cost?

## 4. System
Local stdlib HTTP server bound to 127.0.0.1; plain-JS review UI (no CDN, no storage). Rules: format patterns with whole-word Hindi/English cues and a one-to-one Unicode digit normalization copy. Model: `urchade/gliner_multi-v2.1` (Apache-2.0) loaded offline on CPU; overlapping 120-word windows mapped back to code-point offsets with surface verification. Hybrid: deterministic precedence (rule-validated EMAIL > ID_LIKE > PHONE > POSTAL_CODE > PERSON/ADDRESS > model structured labels with plausible surface), address trimming before rule spans. Final sanitization uses only the user-reviewed spans; overlapping selections are unioned with manual precedence. Threat model: `docs/THREAT_MODEL.md`.

## 5. Data
`dataset_v1`: 25 template families × 4 slices × 30 renders (20% PII-free), split by family into dev (960) and test (2,040); 5 different families form a 300-prompt challenge set used once. Offsets recorded at insertion; validator enforces guide rules. Labels are generator-validated; Devanagari text is not human-verified. Details: `docs/DATA_CARD.md`, `docs/ANNOTATION_GUIDE.md`.

## 6. Evaluation protocol
Fixed before test (`docs/EVALUATION_PLAN.md`): exact-span micro P/R/F1, relaxed IoU≥0.5, entity leakage (gold span not fully covered by any prediction), prompt leakage, false redaction on PII-free prompts, 1,000-resample family-clustered bootstrap with paired differences, per-prompt CPU latency.

## 7. Results (test split; challenge in Table 2)
| Method | P | R | F1 [95% CI] | Entity leakage % [95% CI] | False redaction % | p50 ms |
|---|---|---|---|---|---|---|
| B0 naive | 87.0 | 38.0 | 52.9 [36.8–66.0] | 62.0 [48.5–75.9] | 25.3 | 0.03 |
| B1 Presidio† | 41.1 | 27.9 | 33.2 | 62.9 | 51.1 | 9.6 |
| B2 rules | 97.1 | 45.8 | 62.3 [45.5–75.9] | 54.2 [38.0–70.0] | 0.0 | 0.09 |
| B3 GLiNER | 35.8 | 31.2 | 33.3 [23.4–44.3] | 55.8 [47.5–63.3] | 38.1 | 175 |
| B4 hybrid | 73.0 | 65.6 | 69.1 [57.4–79.3] | 34.0 [24.0–43.7] | 31.4 | 175 |
| A1 (B4 − cues) | 64.4 | 62.1 | 63.2 [51.9–73.8] | 37.4 [28.2–46.9] | 33.3 | 175 |

Per slice, B4 entity leakage is 14.0% (S1), 55.7% (S2), 14.7% (S3), 51.5% (S4). Per class, B4 leaks 0% of EMAIL and POSTAL_CODE, 6.2% ID_LIKE, 9.4% PHONE, 50.4% PERSON and 100% ADDRESS. Challenge: B4 F1 69.7 [48.4–87.0], leakage 32.1% [7.6–56.9] (5 families; very wide intervals). †B1 was added post hoc (exp-v1b, `paper/tables/exp-v1b_test.md`) with an untuned English spaCy configuration; Presidio has no Hindi model, so its S2/S4 recall (15.1%/15.4%) reflects a coverage limitation, not a weakness on languages it advertises. Paired B4−B1 entity leakage: −41.2 to −15.7 points.

## 8. Error analysis
(1) Devanagari names: model recall ≈10%; rules find names only after explicit cues. (2) Addresses: the model returns street and locality fragments; under strict full-coverage leakage every address leaks. (3) Model mislabels numbers (phone→postal code, ID→phone); the hybrid's rule precedence corrects these when a rule fires. (4) Emails truncated at reserved `.invalid` TLD by the model; rules cover all emails. (5) False redactions on the 360 PII-free test prompts: B4 produced 143 false spans — 104 model ADDRESS predictions, 32 PHONE, 7 POSTAL_CODE; 91 of the 143 are plain words (e.g. place names), 52 contain digits (distractor amounts, years, order numbers).

## 9. Limitations and ethics
Synthetic templates from 25 families; one author wrote templates and challenge set; no human verification of Devanagari; one machine; one run; strict leakage metric; Windows PyTorch wheel bundles non-OSI Intel runtimes (open decision). No human subjects, surveys or real prompts were used. The tool cannot protect data after the user copies it elsewhere.

## 10. Reproducibility
Pinned packages (`requirements-w04.lock.txt`), pinned model revision and hash, seeded generator reproducing frozen hashes, single command per split (`README.md` §4).

## References
- G. Vats et al. 2026. REDACT: A Systematically Controlled Multilingual Benchmark for Personal Information Detection. EMNLP 2026 Industry Track, 3426–3440. doi:10.18653/2026.emnlp-industry.204
- H. Shen, Z. Gu, H. Hong, W. Han, H. Chai. 2026. PII-Bench: Evaluating Query-Aware Privacy Protection Systems. ACL 2026, 4991–5026. doi:10.18653/v1/2026.acl-long.227
- *[TODO: further references only after personal reading.]*
