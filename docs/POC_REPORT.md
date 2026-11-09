# POC / G0 feasibility report (plan §15.2)

- **Date, owner, commit:** 2026-11-09 · solo owner (D05) · branch `feat/w05-hybrid`, exp-v1 results commit `0c4a3d2`.
- **Machine A:** Windows 11 x64, AMD Ryzen 7 7840HS (16 logical CPUs), 15.3 GB RAM visible (~3–3.5 GB free during runs), 458 GB free disk; Python 3.12.4 `.venv`; torch 2.15.0+cpu; CPU only. Commands and outputs: `docs/STATUS.md`.
- **Machine B:** **N/A** — one machine only (D06); two-machine reproducibility replaced by same-laptop clean regeneration (D10, advisor pending). Evidence so far: dataset regeneration reproduces all frozen SHA-256 hashes.
- **Rules smoke:** test split B2: TP/FP/FN from `results/exp-v1/test_metrics.json`; P 97.1, R 45.8; EMAIL/POSTAL_CODE leakage 0%; misses PERSON without cues, all ADDRESS, PAN with Devanagari cue `पैन`.
- **Unicode/offset tests:** `python -m unittest discover -s tests` → 94+ tests OK (code-point offsets, emoji, Devanagari matras/virama, Devanagari digits, placeholder collision, UTF-16 conversion in Node tests). 0 offset mismatches from GLiNER on all runs.
- **GLiNER:** `urchade/gliner_multi-v2.1@443d26d6` (Apache-2.0), safetensors SHA-256 verified; offline load ~8 s (probe) / ~20 s (in benchmark process); warm p50 ~171–175 ms, p95 ~214–237 ms per short prompt; peak working set 3,473 MB. Failure modes: misses Devanagari names (recall S2 9.5%, S4 13.2%), truncates emails at `.invalid`, fragments addresses, mislabels numbers.
- **Presidio B1:** license audited (MIT stack); **not installed / not run** (W07 open).
- **End-to-end offline UI:** paste → detect (rules/ner/hybrid, truthful engine label, degraded mode) → review (toggle/relabel/remove/add) → sanitize → copy demonstrated in the built-in browser with fictional text; known gaps: no keyboard-only/mobile audit yet, no automated E2E.
- **Hindi annotation capability:** **not available** — owner cannot read Devanagari (D12); S2/S4 labels generator-validated only; disagreements: none measured (no second annotator).
- **Closest papers read:** REDACT (EMNLP 2026 Industry) and PII-Bench (ACL 2026) — metadata verified; full reading pending; overlap high for REDACT (`docs/LITERATURE_MATRIX.md`).
- **Unresolved open-source license issues:** D21 (Intel MKL/OpenMP runtimes inside Windows PyTorch wheel).

## Decision
- **Engineering: GO (conditional).** Rules + review + sanitize work locally; Unicode tests pass; GLiNER loads offline on CPU within budget; hybrid measured.
- **Academic registration: NO decision by the agent.** Blocking items for the owner/advisor: D12 Hindi verification gap, D11/D10 solo-protocol amendments, D21 runtime license, 13 more literature rows, contribution framing vs REDACT, deadline/venue (D13–D15).
- **Advisor decision and date:** not obtained.
