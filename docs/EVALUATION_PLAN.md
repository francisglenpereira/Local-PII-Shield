# Evaluation plan — experiment `exp-v1` (fixed before opening test results)

- **Date fixed:** 2026-11-09, before any method was run on `test` or `challenge`. **Data:** `dataset_v1` (manifest `data/manifests/dataset_v1.json`; test SHA-256 `7a28e8fa…926c`, challenge `a9f73976…45d5`).
- **Research questions (plan §12.1):** RQ1 per-slice/per-class detection and leakage of local methods; RQ2 does B4 hybrid reduce leakage vs B2 and B3 alone, at what precision/false-positive/latency cost.

## Methods (plan §12.2)
| ID | Method | Status for exp-v1 |
|---|---|---|
| B0 | Naive regex: ASCII-digit phone/PIN/12-digit ID + simple email; no cues, no Unicode digits | run |
| B1 | Presidio comparator | **not run in exp-v1** — not installed yet (W07 pending); reported as missing, not as a result |
| B2 | Project rules (`pii.core.rules_detect`) | run |
| B3 | GLiNER multi v2.1 @443d26d6, CPU, threshold 0.5 (default, **not tuned**), windows 120/30 words | run |
| B4 | `pii.hybrid.hybrid_merge(B2, B3)` | run |
| A1 | B4 with `rules_detect(use_context=False)` (no cue checks, no cue PERSON) | run |

No method is tuned on `test` or `challenge`. `dev` is used only for a sanity run before `test`. Test and challenge are each run **once** for exp-v1; any later change gets a new experiment ID.

## Metrics (plan §12.3)
1. **Exact-span P/R/F1:** a prediction is TP iff `start`, `end`, `label` equal a gold span; one-to-one matching. Micro over all entities; per class; per slice. Zero denominators reported as `null`.
2. **Relaxed:** same label and character IoU ≥ 0.5, one-to-one (greedy by IoU); reported separately, never as exact.
3. **Entity leakage rate:** gold spans not fully covered by the union of predicted spans (any label) / all gold spans. Per class and per slice.
4. **Prompt leakage rate:** PII prompts with ≥1 leaked gold span / PII prompts.
5. **Over-redaction:** (a) false-redaction rate on PII-free prompts = PII-free prompts with ≥1 prediction / PII-free prompts; (b) predicted characters outside any gold span / predicted characters.
6. **Uncertainty:** 95% percentile bootstrap, 1,000 resamples of **template families** (clustered), seed 2026; paired B4−B2 and B4−B3 differences on the same resamples. With 17 test families the intervals are expected to be wide.
7. **Latency:** wall-clock per prompt, batch 1, after model load; p50/p95/mean per method on this laptop; model load time reported separately. B4/A1 latency = B3 + rules + merge, measured on the same cached B3 call.
8. Manual review (UI) is never mixed into automatic metrics.

## Reporting rules
Report exact counts and denominators; include challenge even if worse; report negative results (a method may lose to rules). Results are **synthetic-template results only**; they do not measure performance on real prompts. Devanagari labels are generator-validated, not human-verified (D12).
