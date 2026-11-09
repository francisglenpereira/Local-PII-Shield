# G0 / 7-day feasibility checklist (status 2026-11-09; evidence in docs/STATUS.md and docs/POC_REPORT.md)

- [x] Rules POC runs with all unit tests passing on the one available laptop (second laptop N/A, D06/D10 pending advisor).
- [x] No user PII or external cloud request in code/demo or logs (static tests, sockets-blocked model run).
- [~] Annotation and Romanization guide drafted (v1.0). **Hindi-literate verification NOT done** (D12 blocker).
- [x] Pinned Apache-2.0 GLiNER `urchade/gliner_multi-v2.1@443d26d6` downloaded once (one laptop).
- [x] GLiNER CPU inference offline; p50/p95 and memory logged (one laptop).
- [x] Offset integrity, Devanagari digits, emoji and placeholder collision tests pass.
- [~] Presidio license audit documented; **import/run not attempted yet** (W07).
- [x] End-to-end local analyze -> review -> sanitize -> copy demonstrated (fictional text).
- [~] REDACT and PII-Bench entered in the matrix (metadata verified; full papers not yet read by owner).
- [ ] Advisor confirms paper/submission requirements and contribution framing.
- [x] `docs/POC_REPORT.md` written with evidence; engineering GO (conditional), academic decision left to owner/advisor.

Legend: [x] done with evidence · [~] partial · [ ] not done. DO NOT commit to academic claims solely on these results.
