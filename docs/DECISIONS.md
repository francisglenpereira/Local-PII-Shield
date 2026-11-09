# Decisions and approvals

Format per master plan §0.4. Status: FIXED / APPROVED / PROVISIONAL / OPEN / SUPERSEDED.
Change decisions only with date, reason, impacts and approver. Superseded rows are kept, not deleted.

## Active decisions

| ID | Status | Decision | Why | Owner | Approval | Date | Reopen trigger |
|---|---|---|---|---|---|---|---|
| D01 | FIXED | English/Hindi/Hinglish/mixed-script only; no Kannada | Owner's explicit request | Owner | Owner | pre-2026-11-08 | Never (owner-locked) |
| D02 | FIXED | No required proprietary/paid software/API; required tools and model weights must be open-source/open-licensed (e.g. Apache-2.0, MIT) | Owner's explicit request | Owner | Owner | pre-2026-11-08 | Never (owner-locked) |
| D03 | FIXED | No surveys, field visits, external participants or real private prompts | Owner's explicit request | Owner | Owner | pre-2026-11-08 | Never (owner-locked) |
| D04 | FIXED | Local-first, rules + GLiNER hybrid target, human review | Final master plan | Owner | Owner's start instruction | 2026-11-08 | Only via advisor-approved scope amendment |
| D05 | APPROVED | **Solo project** (one person). Supersedes "two members" in D-old-1 | Owner answer in audit interview | Owner | Owner (chat) | 2026-11-09 | A teammate joins |
| D06 | APPROVED | **One development/test machine**: Windows 11 laptop, Ryzen 7 7840HS, 16 GB RAM, RTX 3050 6 GB. CPU is the baseline, GPU optional. Samsung Galaxy A35 = optional manual responsive-UI check only | Actual available hardware | Owner | Owner (chat) | 2026-11-09 | Second machine becomes available |
| D07 | APPROVED | **Python 3.12 in a project-local `.venv`** (supersedes 3.11 in D-old-2). 3.11 is not installed; 3.12 is, and the POC passes 12/12 on it | Avoid a new global install; good ML wheel support | Owner | Owner (chat) | 2026-11-09 | A required package (GLiNER/torch/Presidio) has no 3.12 wheel |
| D08 | APPROVED | Git initialized locally; untouched POC tagged `poc-v0.1-import`; work on feature branches; nothing pushed to any remote | Rollback + evidence trail | Owner | Owner (chat) | 2026-11-09 | Owner chooses a remote host |
| D09 | PROVISIONAL | FastAPI, React/Vite, CPU GLiNER `urchade/gliner_multi-v2.1` | Plan §4 defaults | Owner | Pending license/install verification | 2026-11-08 | License or CPU-viability failure |
| D10 | PROVISIONAL (needs advisor) | **Two-machine reproducibility → clean-room rerun on the same laptop** (fresh `.venv`, fresh clone) | Only one machine exists (D06) | Owner | Advisor | 2026-11-09 | Second machine available |
| D11 | PROVISIONAL (needs advisor) | **Blind challenge set (300) authored by the owner and frozen + hashed *before* any further rule tuning** ("blind by timing", not by a different author); disclosed as a limitation | Plan §11.1 assumes a second author; solo project (D05) | Owner | Advisor | 2026-11-09 | Teammate joins / advisor rejects |
| D12 | OPEN — G0 BLOCKER for Hindi claims | Owner understands spoken Hindi but **cannot read Devanagari**. No one can currently human-verify S2/S4 Devanagari labels. Proposed mitigation (not yet approved): structured-entity gold offsets are exact by construction; owner reviews S3 Hinglish directly; S2/S4 reviewed via offline romanized rendering (tool license to verify) and reported as "generator-validated, not human-verified" | Plan §11.5, §15.1 | Owner | Advisor, before irreversible registration | 2026-11-09 | Advisor decision |
| D13 | OPEN | Submission deadline and irreversible topic registration date | Schedule depends on it | Owner | Owner/college | — | — |
| D14 | OPEN | Paper acceptance/submission/indexing/fee requirement | Academic feasibility | Owner | Advisor | — | — |
| D15 | OPEN | College ethics sign-off for synthetic-only research | College policy unknown | Owner | Advisor | — | — |
| D16 | OPEN | GLiNER model download (~1.16 GB) permission/bandwidth | P0 feasibility | Owner | Owner | — | — |
| D17 | PROVISIONAL | Plain-JS UI logic unit-tested with Node's built-in `node:test` (Node v24.13.1 already installed; no npm packages) | Testable UI without adding dependencies before the React migration | Owner | Owner ("continue implementation" 2026-11-09) | 2026-11-09 | React/Vite migration (W06) |
| D18 | APPROVED | Final sanitization unions overlapping reviewed spans (label: longest member, manual wins ties, then priority); `reconcile()` is only for automatic proposals | Plan §8.6.2/§8.6.5; prevents partial-overlap leaks and silent loss of manual edits | Owner | Owner (M3 approval) | 2026-11-09 | UI gains an explicit overlap-resolution dialog |
| D19 | APPROVED | Local server accepts only loopback Host names, same-origin JSON POSTs and sources `rules\|cue\|manual` | Plan §6.3/§9.5 threat model; DNS rebinding and cross-site POST defence | Owner | Owner (M5 approval) | 2026-11-09 | FastAPI migration (W02) or new sources (model/hybrid, W04/W05) |
| D20 | DEFERRED | No deterministic ADDRESS rule in the rules engine; ADDRESS stays manual-only until the NER adapter | Plan §8.3 defines ADDRESS as cue + NER spans; a regex-only rule would be speculative | Owner | Owner (M3 instruction: extend only where plan defines deterministic rules) | 2026-11-09 | W04 GLiNER adapter |
| D21 | OPEN (owner/advisor) | Whether the PyPI Windows PyTorch wheel (bundles free but non-OSI Intel MKL + OpenMP runtimes) satisfies D02, or a fully-OSS runtime is required (OpenBLAS PyTorch build, or ONNX Runtime MIT) | LICENSE_AUDIT C1; plan §0.3 allows the Windows host but requires OSS project components | Owner | Advisor | 2026-11-09 | Decision before W05/W12 results are frozen |
| D22 | APPROVED | W04 pins: `urchade/gliner_multi-v2.1@443d26d6` (safetensors only, SHA-256 checked), tokenizer/config `microsoft/mdeberta-v3-base@a0484667`, gliner 0.2.30, torch 2.15.0+cpu, transformers 5.22.2, protobuf 7.36.2; model files project-local in git-ignored `models/`; offline load with telemetry disabled | Reproducible, license-audited, no pickle weights, no duplicate download | Owner | Owner (W04 authorization 2026-11-09) | 2026-11-09 | Any upgrade -> re-run W01 audit |
| D23 | APPROVED | B1 Presidio runs in an isolated, git-ignored `.venv-presidio` (presidio-analyzer 2.2.366, spaCy en_core_web_sm 3.8.0, language en, untuned; LOCATION mapped to ADDRESS) and is reported as a **post-hoc addition (exp-v1b)** because the exp-v1 plan listed B1 as not run | numpy pin conflict with the model env; plan §12.2 requires B1 | Owner | Owner ("continue all milestones" 2026-11-09) | 2026-11-09 | Presidio adds Hindi support / dependency conflict resolved |

## Superseded

| ID | Was | Superseded by | Date |
|---|---|---|---|
| D-old-1 | PROVISIONAL: Two members, paper required, machine hardware as in plan §0 (Machine A + B) | D05, D06 (paper still required) | 2026-11-09 |
| D-old-2 | PROVISIONAL: Python 3.11, FastAPI, React/Vite, CPU GLiNER | D07 (Python), D09 (rest) | 2026-11-09 |
| D-old-3 | OPEN: Fluent Hindi reviewer within the two-person team | D12 | 2026-11-09 |
| D-old-4 | OPEN: Model download permissions, runtime bandwidth, Windows/Linux versions | D06 (OS), D16 (download) | 2026-11-09 |

## Known document conflicts (recorded, not yet edited)
README.md, AGENTS.md, G0_CHECKLIST.md and FINAL_MASTER_PLAN.md (§0.3, §3.1, §11, §12.3, §16, §20.2) still describe two laptops / two members. Per CLAUDE.md the decisions above take precedence; the plan text is left unchanged as the approved baseline.
