# G0 / 7-day feasibility checklist

**This is not filled. Owners must actually execute checks and record dates/evidence.**

- [ ] Both laptops run the rules POC with 12 unit tests passing (save Python/platform versions).
- [ ] No user PII or external cloud request in code/demo or logs.
- [ ] Annotation and Romanization guide drafted; Hindi-literate team member verifies pilot.
- [ ] Both laptops download pinned Apache-2.0 GLiNER `urchade/gliner_multi-v2.1` once.
- [ ] Run GLiNER CPU inference offline on both laptops; log p50/p95 and memory.
- [ ] PII offset integrity, Devanagari digits, emoji and placeholder collision tests pass.
- [ ] Presidio baseline import attempt and license audit documented.
- [ ] End-to-end local analyze -> review -> sanitize -> copy demonstrated.
- [ ] REDACT and PII-Bench read and entered in the 15-paper matrix.
- [ ] Advisor confirms paper/submission requirements and contribution framing.
- [ ] `docs/POC_REPORT.md` includes the go/no-go decision with actual evidence.

DO NOT commit to academic claims solely on the basis of imported POC tests.
