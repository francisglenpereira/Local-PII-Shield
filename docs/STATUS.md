# Execution status / evidence ledger

## How to update
Every entry: Date, owner, commit, ticket, status, commands actually executed,
stdout summary, tests passed/failed, machine, files touched, blocker, next action.
No synthetic benchmark numbers may be invented.
Status vocabulary: Designed / Implemented / Executed / Measured / Reviewed.

Machine (all entries unless stated): Windows 11 laptop, Ryzen 7 7840HS, 16 GB RAM,
RTX 3050 6 GB (unused). Shell: Windows PowerShell 5.1 + Git Bash. Git 2.50.1. Node v24.13.1.
Pythons present: 3.14.3 (default `python`), 3.13, 3.12 (via `py`). 3.11 not installed.

---

## 2026-11-09 — W00 audit + M0 baseline
- **Owner:** solo owner (D05). **Branch:** `feat/m0-m1-baseline-email-fix`. **Baseline:** commit `540d3f7`, tag `poc-v0.1-import`.
- **Status:** W00 **Executed** on one laptop. Second laptop: N/A (D06, D10).
- **Commands and observed results:**
  - `python -B -m unittest discover -s tests -v` (3.14.3) → `Ran 12 tests ... OK`
  - `py -3.12 -B -m unittest discover -s tests -v` → `Ran 12 tests ... OK`
  - `py -3.13 -B -m unittest discover -s tests` → `Ran 12 tests ... OK`
  - In-process smoke of `pii.server.Handler` on 127.0.0.1:8765 with fictional text (script kept outside repo):
    `GET /health` 200; `/`, `/app.js`, `/style.css` 200; `/../pii/core.py` 404;
    malformed JSON / missing text / >10,000 chars / bad span / bad label / extra key / invalid UTF-8 → 422,
    body >60,000 bytes → 413; none echoed the input. Connection to the laptop's LAN IP on 8765 timed out
    (loopback-only bind confirmed). Server stopped; port 8765 not listening afterwards.
- **Defects found (rules engine, not yet fixed unless noted):**
  1. EMAIL followed by `.` not detected — the app's default demo text leaks its email. → fixed in M1 below.
  2. Kannada digits (U+0CEB, U+0CEC) in `tests/test_core.py` despite no-Kannada rule. → fixed in M1 below.
  3. PERSON over-capture: `Mera naam Sita Rao hai` → `Sita Rao hai`; `सीता है`; `सीता।`; `ravi kumar and`.
  4. PHONE span can include a trailing space (`'9000000000 '` before ` .`).
  5. `sanitize()` re-runs `reconcile()`: overlapping manual spans silently dropped; PHONE outranks ID_LIKE (plan §8.6 says opposite).
  6. PIN cue matched as substring (`spinning` contains `pin`).
  7. No `ID`/`PAN`/`पहचान` cues, no PAN pattern, no ADDRESS rule.
  8. UI: rule score shown as "%", copy stays enabled after toggling spans, no in-prompt highlighting.
  9. Server: no Host-header check (DNS rebinding), accepts `text/plain` POST, trusts Content-Length. Low impact (stateless, loopback).
- **Files touched (M0):** `.gitignore` (ignore `*.safetensors`, `*.bin`, `*.pt`, `.claude/settings.local.json`), `docs/DECISIONS.md`, `docs/STATUS.md`.
- **Blockers:** D12 (no Devanagari reader) for Hindi label claims; D10/D11 need advisor.
- **Next:** M1 (email trailing punctuation + language-neutral digit test).

---

## 2026-11-09 — M1: EMAIL trailing punctuation + remove Kannada digits (W03/W09)
- **Status:** **Implemented + Executed** (unit tests and local HTTP smoke). Not Measured (no benchmark yet).
- **Files:** `pii/core.py` (EMAIL end guard only), `tests/test_core.py` (Kannada digits → Devanagari + full-width digits; new `TestEmailBoundaries`, 5 test methods, 20 subtests).
- **Change:** EMAIL end lookahead `(?![\w.-])` → `(?![\w-]|\.[\w-])`. A trailing `.` that does not start another domain label is now allowed and left outside the span.
- **Test-first evidence:** before the fix, `py -3.12 -B -m unittest discover -s tests` → `Ran 17 tests ... FAILED (failures=6)`; the failures were exactly the trailing-`.` cases (`.`, `..`, `...`, `. Next sentence`, subdomain+plus-tag, default UI demo prompt).
- **After the fix:** `py -3.12|-3.13|-3.14 -B -m unittest discover -s tests -v` → `Ran 17 tests ... OK` on all three.
- **HTTP smoke (fictional text):** `POST /analyze` now returns EMAIL `[29,49]`; `POST /sanitize` → `... Email [PII_EMAIL_1]. ...` (full stop preserved), `redaction_count` 3. Server stopped cleanly.
- **Kannada check:** scan of all tracked files for code points U+0C80–U+0CFF → none.
- **Limitations:** EMAIL is still a format heuristic (no RFC compliance, ASCII-only domains); defects 3–9 above remain open.
- **Next:** M2 — PERSON boundary over-capture (`hai`, `है`, danda, lowercase run-on), test-first.

---

## 2026-11-09 — M2: PERSON cue boundaries (W03/W09)
- **Status:** **Implemented + Executed**. Env: `.venv` Python 3.12.4 (stdlib only, no packages).
- **Files:** `pii/core.py` (PERSON regex + `_person_span` trimming), `tests/test_person.py` (new, 5 methods / 25 subtests).
- **Change:** cue matching is case-insensitive only inside the cue (previously `(?i)` also made the name pattern match lowercase run-on words); optional honorific skipped (`Dr.`, `Shri`, `श्री` ...); Devanagari name tokens exclude danda, Devanagari digits and U+0970 but keep matras/virama/ZWJ/ZWNJ; candidate trimmed at first stop word (`hai`, `and`, `aur`, `ji`, `है`, `को`, ...) or, after a Capitalized first token, at the first lowercase Latin token. Added `mera naam hai X` / `मेरा नाम है X` cue variants.
- **Test-first evidence:** before: `.venv\Scripts\python.exe -B -m unittest tests.test_person` → `Ran 5 tests ... FAILED (failures=17)`. After: `.venv\Scripts\python.exe -B -m unittest discover -s tests` → `Ran 22 tests ... OK`.
- **Spot check:** plan §11.4 example `Mera naam Sita Rao hai. Email demo@example.invalid.` → PERSON `[10,18]`, EMAIL `[30,50]` (matches the plan's gold offsets). HTTP smoke unchanged and passing (server stopped cleanly).
- **Limitations:** still cue-only (no cue → no PERSON); a capitalized non-name word after a name (e.g. a city) is still captured; stop-word list is a heuristic, not the future `ROMANIZATION_POLICY.md`.

---

## 2026-11-09 — M3: rule boundaries, ID/PAN cues, reviewed-span precedence (W03/W05/W09)
- **Status:** **Implemented + Executed**.
- **Files:** `pii/core.py`, `pii/server.py`, `tests/test_rules_review.py` (new, 16 methods), `tests/test_server.py` (new; HTTP tests on an ephemeral loopback port).
- **Changes:**
  - PHONE: separators allowed only between digits → span always ends on a digit (no trailing space/hyphen).
  - Context cues (`_has_context`) now match whole words only (not adjacent to a letter/digit/`_`/Devanagari letter or mark): `spinning`≠`pin`, `paid`≠`id`, `Japan`≠`pan`.
  - ID cues extended to the plan §8.3 list: `ID`, `PAN`, `पहचान` added (with `aadhaar`, `aadhar`, `आधार`, `identity`). PAN-like format `[A-Z]{5}[0-9]{4}[A-Z]` accepted as ID_LIKE **only with an ID cue**; format-only, no validity claim.
  - Automatic proposal priority: ID_LIKE now outranks PHONE (plan §8.6.3). Example `aadhaar 90000 00000 00` previously proposed PHONE for 10 of the 12 digits.
  - New `resolve_reviewed()` for final sanitization: overlapping *selected* spans are unioned (never redact less than selected, never double-mask); label = longest member, manual wins ties, then priority. `reconcile()` is now used only for automatic proposals.
  - Server `/sanitize` no longer calls `reconcile()` (which overrode manual choices) and returns `merged_overlaps`.
- **Test-first evidence:** `tests.test_rules_review` before → `Ran 16 tests ... FAILED (failures=14)`. `tests.test_server` (2 HTTP cases) before server fix → `FAILED (failures=2)`: manual relabel lost (`[PII_ID_LIKE_1]` instead of `[PII_PHONE_1]`) and a partial overlap **leaked `Sita`** (`aa Sita [PII_PERSON_1] bb`).
- **After:** `.venv\Scripts\python.exe -B -m unittest discover -s tests` → `Ran 41 tests ... OK`. HTTP smoke (fictional text) passes; server stopped.
- **Deferred (not blocked):** ADDRESS has no deterministic rule. Plan §8.3 defines it as cue + NER spans + nearby tokens, so it belongs with the GLiNER adapter (W04); until then ADDRESS is manual-only in the UI. No comprehensive ID/PAN detection is claimed.

---

## 2026-11-09 — M4: UI reliability (W06 partial / W08 partial)
- **Status:** **Implemented + Executed** (unit tests + manual browser check in the Claude desktop built-in browser on this laptop). Not a full W06 (React UI not started; no Playwright).
- **Files:** `web/spans.js` (new: pure span helpers, browser + Node), `web/app.js` (rewired), `web/index.html`, `web/style.css`, `pii/server.py` (serves `/spans.js`), `tests/js/spans.test.js` (new, Node built-in `node:test`, no packages), `tests/test_web_static.py` (new), `tests/test_server.py` (+static file test).
- **Changes:**
  - Stale output: any checkbox toggle, relabel, remove, add, text edit or clear invalidates the sanitized output and disables Copy; Copy re-checks `selectionKey(text, accepted spans)` before writing to the clipboard; a sanitize response is discarded if the selection changed while it was in flight.
  - Spans shown clearly: highlighted read-only copy of the prompt (`<mark>` + text nodes; selected = solid underline, not selected = dashed + strike-through, i.e. not colour-only), per-span label selector, code-point offsets, legend.
  - Scores: shown as `rules · heuristic score 0.92` / `manual selection` with the note "Scores are rule heuristics for ordering, not probabilities" (previously `92%`).
  - Overlapping manual additions warn that overlapping selections are merged; `merged_overlaps` from the server is reported.
- **Test-first evidence:** before implementation `tests.test_web_static` → `Ran 4 tests ... FAILED (failures=1, errors=3)`; Node tests could not load the missing module.
- **After:** `.venv\Scripts\python.exe -B -m unittest discover -s tests` → `Ran 46 tests ... OK`; `node --test "tests/js/*.test.js"` (Node v24.13.1) → `tests 8, pass 8, fail 0`; `node --check web/app.js web/spans.js` → exit 0.
- **Browser check (fictional text, http://127.0.0.1:8765, server stopped afterwards):** default prompt → 3 highlights (PERSON, EMAIL, POSTAL_CODE), sources shown as heuristic scores; sanitize → Copy enabled; unticking EMAIL → Copy disabled and output replaced by "Selection changed..."; prompt containing `<img onerror=...><b>...</b>` → rendered as literal text, 0 injected elements, handler not executed; localStorage/sessionStorage/cookies empty.
- **Limitations:** no automated DOM/E2E test (manual check only); keyboard-only and mobile-width checks not yet done; no range editor for adjusting an existing span (Remove + Add instead).

---

## 2026-11-09 — M5: local server hardening (W08 partial)
- **Status:** **Implemented + Executed** (automated negative tests + browser re-check). Not an independent security review.
- **Files:** `pii/server.py` (rewritten request boundary; same endpoints and response shapes), `tests/test_server.py` (+ host/origin, validation and header test classes).
- **Changes:**
  - Host allow-list `127.0.0.1:<port>`, `localhost:<port>` on every route → 403 otherwise (DNS-rebinding defence).
  - POST: cross-origin `Origin` (incl. `null`, other port, https) → 403; `Sec-Fetch-Site` other than `same-origin`/`none` → 403; non-JSON content types (`text/plain`, form types) → 415. No CORS headers are ever sent; OPTIONS/PUT/DELETE → 501 from the stdlib.
  - Body: chunked or missing length → 411; non-numeric/negative `Content-Length` → 400; 0 or > 60,000 bytes → 413; short body → 400; 5 s socket timeout drops stalled clients; deeply nested JSON (RecursionError) → 422; body must be an object with string `text`.
  - Reviewed entities strictly typed: exactly `start,end,label,score,source`; int offsets (no bool/float/str); finite numeric score; known label; source in `rules|cue|manual`; list capped at 1,000.
  - Any unexpected exception → generic `500 {"error":"internal error"}`; errors close the connection and never echo input.
  - Headers on all app responses: `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, CSP adds `form-action 'none'; frame-ancestors 'none'` (plus existing no-store, nosniff).
- **Test-first evidence:** before → `.venv\Scripts\python.exe -B -m unittest tests.test_server` → `Ran 21 tests ... FAILED (failures=31, errors=2)`; the truncated-body case hung until the client's 15 s timeout.
- **After:** `.venv\Scripts\python.exe -B -m unittest discover -s tests` → `Ran 64 tests in 7.878s OK`; `node --test "tests/js/*.test.js"` → `tests 8, pass 8, fail 0`.
- **Browser re-check (fictional default prompt):** detect → sanitize → Copy enabled under the hardened server; CSP header served as above. Server stopped; port 8765 not listening.
- **Residual risks:** stdlib `http.server` is not a production server; local malware or browser extensions are out of scope; 501 responses from the stdlib use its default HTML error page (no user data); `Origin`-less non-browser clients on the same machine are allowed by design (needed for local tools/tests).

---

## 2026-11-09 — W01 license audit (commit 8807471)
- **Status:** **Reviewed** (agent, from HF Hub API + PyPI JSON metadata); owner/advisor sign-off pending. See `docs/LICENSE_AUDIT.md`.
- Pinned `urchade/gliner_multi-v2.1@443d26d6` (Apache-2.0; safetensors SHA-256 recorded), base encoder `microsoft/mdeberta-v3-base@a0484667` (MIT), gliner 0.2.30 / torch 2.15.0 / transformers 5.22.2 (OSI). Presidio stack audited (MIT/Apache), not installed.

## 2026-11-09 — W10 annotation guide + romanization policy v1.0 (commit 8b6e268)
- **Status:** **Designed** (not yet frozen by a dataset generator). Files: `docs/ANNOTATION_GUIDE.md`, `docs/ROMANIZATION_POLICY.md`. Schema example offsets verified programmatically ([10,18], [30,50]).
- Devanagari labels are declared `generator_validated`, not human-verified (D12).

## 2026-11-09 — W04 GLiNER CPU feasibility (offline, 1 laptop)
- **Status:** **Executed + Measured** (feasibility only; **no accuracy claim**). Not integrated into the app/API.
- **Files:** `research/gliner_cpu_feasibility.py` (new), `requirements-w04.txt` (direct pins), `requirements-w04.lock.txt` (39 resolved), `docs/LICENSE_AUDIT.md` §4–6, `docs/DECISIONS.md` (D21–D22). Model files in git-ignored `models/`; raw JSON in git-ignored `results/w04/gliner_cpu_20261109T033659+0000.json`.
- **Resources before run:** RAM 15.3 GB total / ~3.0–3.5 GB free (other apps open); C: 458.5 GB free; Ryzen 7 7840HS, 16 logical CPUs.
- **Commands:**
  - `.\.venv\Scripts\python.exe -m pip install --no-cache-dir --only-binary=:all: -r requirements-w04.txt` → success (torch `2.15.0+cpu`, 126.7 MB wheel).
  - `... research\gliner_cpu_feasibility.py download` → ~110 s; only `gliner_config.json` + `model.safetensors` (1,155,830,112 B, **SHA-256 verified**) + pinned tokenizer/config files.
  - `... research\gliner_cpu_feasibility.py bench` → `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, telemetry disabled, **Python sockets blocked**; batch 1, threshold 0.5, 3 warm-up, 10 iterations × 8 fictional prompts (2 per slice S1–S4), torch threads 8, CUDA unused.
- **Results (this laptop, CPU):** import 11.66 s; model load 8.18 s; first inference 0.476 s; warm latency n=80: **p50 171.5 ms, p95 214.3 ms, mean 179.2 ms, max 267.6 ms**; per-prompt p50 157–209 ms (S2 Devanagari prompts slowest). Memory (process working set): after load 2,370 MB, **peak 3,473 MB**, end 1,704 MB. Offset check `text[start:end]==entity text`: **0 mismatches**.
- **Failures fixed on the way (evidence-driven, one retry each):** (1) tokenizer load failed — `protobuf` missing for SentencePiece extraction → pinned `protobuf==7.36.2` (BSD-3-Clause) + placed pinned encoder `config.json` with the tokenizer; (2) offline encoder `AutoConfig` lookup by hub name → cache pinned `config.json` via `main` and assert it resolves to `a0484667`. A transformers "incorrect regex pattern" warning was checked: tokenizer output identical to raw SentencePiece on 4/4 test strings.
- **Qualitative only (8 demo prompts, not a benchmark):** English/Hinglish names found; Devanagari names missed; emails truncated at `.invalid`; a 10-digit phone labelled POSTAL_CODE and a 12-digit Aadhaar-style ID labelled PHONE. Motivates B4 hybrid evaluation; proves nothing about accuracy.
- **Limitations:** single run, one machine, background apps active; working-set memory ≠ total commit; tokenizer-length/windowing (plan §8.5) not yet tested; C1 (Intel MKL/OpenMP in Windows torch) open.

---

## 2026-11-09 — W04/W05 (part 1): GLiNER adapter, chunking, B4 hybrid reconciler
- **Branch:** `feat/w05-hybrid` (from `feat/w01-w10-w04`). **Status:** **Implemented + Executed** (unit + one real-model offline test). Not yet wired into the server.
- **Files:** `pii/gliner_adapter.py` (new), `pii/hybrid.py` (new), `pii/core.py` (`rules_detect(use_context=False)` = A1 ablation hook), `tests/test_gliner_adapter.py`, `tests/test_hybrid.py` (new).
- **Adapter:** pinned checkpoint from project-local snapshot, offline env flags + telemetry off, CPU, lazy thread-safe `load()`, states `not_installed|not_loaded|loading|ready|error` (error reported as exception class name only). Whole-word overlapping windows (120 words, overlap 30; checkpoint `max_len` 384); spans remapped to original code-point offsets, verified `text[s:e]==surface`; spans touching interior window edges dropped (seen whole in the neighbour); unknown model labels ignored.
- **Hybrid (plan §8.6):** precedence tiers — rules EMAIL > ID_LIKE > PHONE > POSTAL_CODE > PERSON/ADDRESS (cue or model) > model structured labels (only with plausible surface: `@`+domain dot, or ≥6 digits); identical rule+model span → source `hybrid`; ADDRESS overlapping a rule span is trimmed (trailing punctuation and postal cue words removed); output sorted, non-overlapping, order-independent (property test, 200 random cases).
- **Tests:** before implementation → `ModuleNotFoundError` for both modules. After: `.venv\Scripts\python.exe -B -m unittest tests.test_gliner_adapter tests.test_hybrid` → `Ran 22 tests OK (skipped=1)`; with `PII_RUN_MODEL_TESTS=1` → `Ran 22 tests in 24.0s OK` (real model, ~470-word prompt, 0 offset rejections). Full suite → `Ran 86 tests OK (skipped=1)`.
- **Limitations:** hybrid policy is designed, not yet measured; window size chosen conservatively, not tuned; PERSON/ADDRESS boundary errors of the model are passed through for human review.

---

## 2026-11-09 — Milestone B: hybrid/NER modes in the local server and UI (W02 partial, W06 partial)
- **Status:** **Implemented + Executed**. Stdlib server kept (FastAPI migration not done; D19 reopen trigger "new sources" applied).
- **Files:** `pii/server.py`, `pii/gliner_adapter.py` (inference lock), `web/index.html`, `web/app.js`, `web/style.css`, `tests/test_server.py` (+`TestEngineModes`, `TestDegradedMode`).
- **Behaviour:** `POST /analyze` accepts `mode` = `rules|ner|hybrid` (omitted = auto: hybrid if model ready, else rules + explicit degraded warning); response adds truthful `engine_used`, `model_state`, `warnings` (old `engine` key kept = `engine_used`). Explicit `ner`/`hybrid` with no model → 503 without echo. New `GET /model-status` (id, revision, state, device, offline flag; no paths). `/health` adds `model_ready`. Sanitize accepts sources `model`, `hybrid`. Server starts immediately; model loads in a background thread; `--rules-only` flag skips it. UI: engine selector, model status line (polls while loading), status shows engine used + warnings.
- **Fix found by tests:** early 403 replies closed the socket before reading a small POST body → intermittent `WinError 10053` on the client; server now drains bodies ≤ 60 KB before an early error reply (3/3 repeated runs green).
- **Tests:** before → `tests.test_server` `Ran 30 FAILED (failures=7, errors=6)`; after → full suite `Ran 94 tests OK (skipped=1)`; Node `pass 8 fail 0`.
- **Browser check (real model, fictional text):** background load to `ready` in 16.7 s; Auto mode → `Engine used: hybrid`; PERSON/POSTAL_CODE shown with source `hybrid` (rules + model agree), EMAIL `rules`; the Devanagari name `रवि कुमार` was **not** detected (consistent with W04). Server stopped.

---

## 2026-11-09 — Milestone C (W10/W11): synthetic dataset v1, family-disjoint split, challenge set
- **Status:** **Implemented + Executed**; test and challenge files **frozen** by SHA-256 in `data/manifests/dataset_v1.json` (committed). Record files are git-ignored (`data/private_generated/`) because generated phone numbers are format-valid.
- **Files:** `research/dataset_templates.py`, `research/generate_dataset.py`, `tests/test_dataset.py` (commit 4c93bbe); manifest (this commit).
- **Design:** seed 2026; 25 template families (20 with PII, 5 PII-free) × 4 slices × 30 renders = 3,000; family-level split 8 dev / 17 test families (dev 960 = 240/slice, 32%; test 2,040 = 510/slice, 68% — deviates from 225/525 because whole families are kept together, plan §11.1). Challenge: 5 separate families × 4 × 15 = 300, different structures, never used for tuning. Perturbations: Devanagari digits (S2/S4 40%, S3 10%), phone formats, Hinglish spelling variants (30% of S3), lowercase names, emoji prefix, six-digit amount distractors.
- **Gold entities (test):** PERSON 1,320 · EMAIL 480 · ID_LIKE 480 · PHONE 480 · ADDRESS 360 · POSTAL_CODE 120 (all ≥100). PII-free prompts: exactly 20% per slice. Prompt length (code points): median 75, p95 97, max 118 (below the 1,000 design cap; chunking is not exercised by this dataset).
- **Commands:** `.venv\Scripts\python.exe -B -m unittest tests.test_dataset` → `Ran 7 tests OK` (determinism, sizes, 20% negatives, family disjointness, ≥100/class, validator catches bad offsets/edges/labels/S1-Devanagari/Kannada/unsynthetic/duplicates/family-crossing). `python research\generate_dataset.py` → 0 validation errors.
- **Validator finding fixed:** slice script rule had counted Devanagari *digits* as Devanagari script; corrected to letters only (digit script is an independent perturbation per ROMANIZATION_POLICY §3).
- **Honest limits:** templates and challenge were written by the agent (not by a second person, D11 pending advisor); Devanagari text not human-verified (D12); only 25 + 5 families → family-clustered CIs will be wide; templated text is easier than real prompts.

---

## 2026-11-09 — Milestone D (W12/W13): exp-v1 benchmarks executed once on frozen test + challenge
- **Status:** **Measured** (this laptop, CPU). Evaluation plan fixed first (commit 9098afd); code 4324245; dev sanity run before test; test and challenge each run **once**; no tuning (GLiNER threshold 0.5 default).
- **Commands:** `.venv\Scripts\python.exe -B research\run_benchmarks.py --split dev|test|challenge` (dev 201 s; test+challenge in one background job). Metric code verified by a hand-calculated fixture (`tests/test_metrics.py`, 6 tests). Dataset regeneration reproduces all 3 frozen SHA-256 hashes.
- **Test (2,040 prompts, 17 families) — micro exact-span, family-bootstrap 95% CI:**
  - B2 rules: P 97.1, R 45.8, F1 62.3 [45.5–75.9], entity leakage 54.2% [38.0–70.0], false redaction on PII-free 0.0%.
  - B3 GLiNER: P 35.8, R 31.2, F1 33.3 [23.4–44.3], leakage 55.8%, false redaction 38.1%.
  - **B4 hybrid: P 73.0, R 65.6, F1 69.1 [57.4–79.3], leakage 34.0% [24.0–43.7], false redaction 31.4%.**
  - A1 (B4 without context cues): F1 63.2, leakage 37.4%. B0 naive: F1 52.9, leakage 62.0%.
  - Paired: B4−B2 leakage **−28.6 to −11.6 pts** (CI excludes 0); B4−B2 F1 −4.9 to +18.4 (inconclusive); B4−B3 F1 +18.9 to +50.9; B4−A1 F1 +0.1 to +12.7.
  - Slices (B4 recall/leakage): S1 86.0/14.0, S2 44.3/55.7, S3 83.8/14.7, S4 48.0/51.5 — GLiNER recall on Devanagari slices only 9.5% (S2) / 13.2% (S4).
  - Classes (B4 leakage): EMAIL 0%, POSTAL_CODE 0%, ID_LIKE 6.2%, PHONE 9.4%, PERSON 50.4%, **ADDRESS 100%** (model fragments addresses into street/locality pieces; strict full-coverage leakage counts the uncovered separator).
- **Challenge (300 prompts, 5 families):** B2 F1 68.7, leakage 47.7%; B4 F1 69.7 [48.4–87.0], leakage 32.1% [7.6–56.9]; A1 false redaction 100% on PII-free challenge prompts (context-free rules flag amounts) — CIs very wide (5 families).
- **Latency (per prompt, warm, CPU):** B2 p50 0.09 ms; B3/B4 p50 ~175 ms, p95 ~237 ms; model load ~20 s.
- **Interpretation limits:** synthetic templates only; one run; one laptop; B1 Presidio not run; Devanagari not human-verified. Negative results kept: GLiNER alone is worse than rules on F1 and adds false redactions; hybrid cost is a 31% false-redaction rate on PII-free prompts.
- Aggregate tables (no prompt text): `paper/tables/exp-v1_{dev,test,challenge}.md`; raw predictions in git-ignored `results/exp-v1/`.

---

## 2026-11-09 — Handoff snapshot (branch `feat/w05-hybrid`, not merged, nothing pushed)
- **Done on this branch:** 473b093 adapter+hybrid · 16a401c server/UI modes · 4c93bbe/8f952c8 dataset v1 · 9098afd evaluation plan · 4324245 metrics/runner + data card + threat model · 3f504b2 literature matrix (2 verified rows) · 9e1e3b5 README · 0c4a3d2 exp-v1 results · b95370e POC report, manuscript v0.1, viva script, G0 checklist.
- **Tests at last full run:** 94 Python OK (1 model test skipped unless `PII_RUN_MODEL_TESTS=1`), 8 Node OK; plus metrics (6) and dataset (7) suites added since → run full suite before merge.
- **Remaining work, in order:**
  1. **W07 Presidio B1** — `presidio-analyzer` 2.2.366 pins `numpy<2.5.0` but the model env has numpy 2.5.4 → use a separate isolated `.venv-presidio` (git-ignored) that writes B1 predictions to `results/exp-v1/*_predictions_B1.json`, then score with `research/metrics.py`; spaCy model license/version must be verified first. Report B1 as a **post-hoc addition** (exp-v1 plan listed B1 as not run).
  2. W08 remaining: keyboard-only and mobile-width (Galaxy A35 optional) UI checks; optional Playwright not installed.
  3. W14: owner reads ≥13 more papers; advisor approves framing (D11–D15, D21).
  4. W15: choose project LICENSE (default MIT) + THIRD_PARTY_NOTICES; clean-room rerun from a fresh clone.
- **Blocked on humans:** D10/D11 solo amendments, D12 Hindi verification, D13–D15 academic dates/venue/ethics, D21 Intel runtime license decision.

---

## 2026-11-09 — W07: Presidio B1 comparator (post-hoc, exp-v1b)
- **Status:** **Measured** (post-hoc addition; not part of the pre-registered exp-v1 run). D23.
- **Files:** `research/baselines/presidio_baseline.py`, `research/score_b1.py`, `requirements-presidio.lock.txt`, `paper/tables/exp-v1b_{test,challenge}.md`, docs (LICENSE_AUDIT §4b, DECISIONS D23, manuscript Table 1).
- **Env:** isolated `.venv-presidio` (Python 3.12.4; presidio-analyzer 2.2.366; spaCy 3.8.18; en_core_web_sm 3.8.0 MIT; numpy 2.4.6) — required because Presidio pins `numpy<2.5.0`. 54 installed distributions report OSI licenses. Default supported English entities in this version: PERSON, EMAIL_ADDRESS, PHONE_NUMBER, LOCATION (India ID recognizers not enabled by default; not tuned).
- **Results (test, 2,040):** B1 P 41.1, R 27.9, F1 33.2, entity leakage 62.9%, false redaction 51.1%, p50 9.6 ms; by slice recall/leakage S1 44.3/47.8, S2 15.1/76.9, S3 36.7/48.5, S4 15.4/78.3 (no Hindi model → coverage limitation). Paired: B4−B1 F1 +23.4 to +47.9 pts, leakage −41.2 to −15.7 pts; B2−B1 leakage −26.6 to +9.9 (inconclusive). Challenge: B1 F1 26.0, leakage 69.2%.

---

## 2026-11-09 — Handoff (latest) — branch `feat/w05-hybrid`, HEAD after W07 commit; not merged; nothing pushed
- **Completed since previous handoff:** W07 Presidio B1 (post-hoc exp-v1b). Full suite: `Ran 107 tests OK (skipped=1)`, Node 8/8.
- **Remaining (next action first):**
  1. W08: keyboard-only walkthrough and mobile-width check of the UI (optional Galaxy A35); record evidence.
  2. W15: owner chooses project LICENSE (plan default MIT — needs owner confirmation, OPEN) and THIRD_PARTY_NOTICES; clean-room rerun from a fresh clone of the merged branch.
  3. W14: owner reads >=13 more papers (rows 3-15), full reads of REDACT/PII-Bench, advisor framing.
  4. Optional per plan cut order: dev-tuned threshold experiment (A2) under a new experiment ID; ADDRESS fragment merging as a new method version.
- **Blocked on humans:** D10/D11 (solo amendments), D12 (Hindi verification), D13–D15 (deadline/venue/ethics), D21 (Intel runtimes in Windows torch), project LICENSE choice.

---

## 2026-11-09 — Product completion: UI gaps, W08 accessibility/mobile, end-to-end acceptance
- **Branch:** `feat/product-completion` (from `feat/w05-hybrid`). **Status:** **Implemented + Executed** (automated tests + manual browser run in the Claude desktop built-in browser; real model loaded; fictional text).
- **Fixed gaps/defects (tests first: 3 static + 2 Node tests failed before):** stale detection results discarded if the text changed while analyzing (plan §10.3); per-span **"Set to selection"** range editing (§10.1.4) with grapheme-safe snapping moved to tested `spans.js`; clipboard failure now selects the sanitized output for manual copy (§10.1.6); **About & privacy** section (§10.1 E); empty-input message; mobile: engine `<select>` overflowed its panel at 375 px → constrained.
- **W08 keyboard:** Tab order prompt → engine → Detect → Clear → label → Add → Sanitize; focus outline solid 2.4 px; Enter on Detect → hybrid result; Space unticks a span → count 2, Copy disabled; Enter on Sanitize → unticked name kept, others redacted; Enter on Copy → clipboard API blocked in the embedded pane → fallback selected the output (direct clipboard write **not verified** in this browser).
- **W08 mobile (375×812 emulation):** `scrollWidth` 375 = viewport; after fix no element extends beyond its panel. Physical Galaxy A35 check not done (optional).
- **E2E (hybrid, real model):** S1 → PERSON `Ravi Kumar` (hybrid), EMAIL, PHONE `+91 90000 00000`; S2 → PERSON `सीता राव` (cue), EMAIL, POSTAL_CODE `५६०००१`; S3 → PERSON `Sita Rao` (hybrid), ID_LIKE `0123 4567 8901`; S4 → PERSON `रवि कुमार` (model), PHONE `९०००००००००` (hybrid), EMAIL. Manual re-add of an existing span merged into one placeholder; non-PII text preserved exactly (`Please call | on | and email |.`).
- **Long prompt:** 8,258 code points (~1,600 words, many model windows), hybrid analyze 5.8 s; 4/4 entities at start, middle and end found; none present in sanitized output; output length delta +9 (placeholders only).
- **Tests:** `Ran 110 tests OK (skipped=1)`; Node `pass 10 fail 0`.

---

## 2026-11-09 — W15 clean room + product readiness
- **Scripts (commit 535f277):** `scripts/start_app.ps1` (`-RulesOnly`), `scripts/run_tests.ps1` (`-WithModel`).
- **Clean room:** `git clone --branch feat/product-completion` into the session scratchpad; `py -3.12 -m venv .venv` (no packages); `scripts\run_tests.ps1` → `Ran 110 tests OK (skipped=1)`, Node `pass 10 fail 0`, `ALL TESTS PASSED`. Dataset regeneration in the clone → dev/test/challenge SHA-256 all match. Server from the clone with no model/torch → `/health` `engine rules, model_ready false`, `/model-status not_installed`, analyze → rules + degraded warning, explicit hybrid → 503. With model files copied (local copy, no download) and the main `.venv` interpreter → `model_ready true`, `ready`, analyze `hybrid`. Full dependency reinstall from PyPI was **not** repeated (avoids re-downloading ~130 MB; W04 install log stands). Clean-room copy deleted afterwards.
- **Deliverable:** `docs/PRODUCT_READINESS.md` — verdict **CONDITIONALLY READY** (limitations and open decisions listed there).

---

## 2026-11-09 — Merged to `main` + final verification
- `main` fast-forwarded to include `feat/m0-m1-baseline-email-fix`, `feat/w01-w10-w04`, `feat/w05-hybrid`, `feat/product-completion` (all ancestors; 0 unmerged commits each). Nothing pushed.
- **Defect 1 (fixed, commit 9518ef1):** first `run_tests.ps1 -WithModel` on `main` → `Ran 110 tests FAILED (errors=1)` (`test_missing_length_or_chunked_body_rejected`); reproduced 28/300 `ConnectionAbortedError` on chunked requests rejected with 411 before the body was read. Fix: bounded chunked-body drain. Repro after fix: 300/300 → 411. New regression test (150 requests).
- **Launch check:** `powershell -ExecutionPolicy Bypass -File .\scripts\start_app.ps1` → app served at `http://127.0.0.1:8765`, opened in the built-in browser; model ready after 17 s; detect → sanitize OK.
- **Defect 2 (fixed):** header text "Offline rules engine" was stale (model also runs) → corrected; static test added.
- **Added:** `THIRD_PARTY_NOTICES.md`.
- **Final tests on `main`:** `scripts\run_tests.ps1 -WithModel` → `Ran 112 tests OK` (0 skipped), Node `pass 10 fail 0`, `ALL TESTS PASSED`.
- **Not finished vs plan:** FastAPI `/api/v1` backend (W02) and React/TS UI (W06) not implemented (stdlib server + plain-JS UI under plan §4 fallback); two-laptop install (one machine only); physically network-disconnected run; screen-reader/phone/Playwright checks; owner/advisor items. See `docs/PRODUCT_READINESS.md` §6c.

---

## 2026-11-09 — IEEE conference paper sources (W14)
- **Status:** **Designed + statically checked; NOT compiled** (no LaTeX toolchain on this laptop; installing one needs owner approval). Page count and layout **unverified**; estimated ~5 pages by density (6-page target likely not met; no filler added).
- **Files:** `paper/main.tex` (IEEEtran conference; abstract, keywords, introduction, related work, system design incl. implementation/verification and threat model, data and protocol, results, error analysis, discussion/limitations, conclusion, acknowledgment placeholder with AI-use disclosure), `paper/references.bib` (11 entries, each verified on 2026-11-09 via ACL Anthology / arXiv / Crossref / official repos), `paper/generated/*.tex`, `research/make_paper_assets.py`, `paper/check_paper.py`, `paper/BUILD.md`.
- **Evidence used:** only `results/exp-v1/test_metrics.json`, B1 predictions (post-hoc, marked †), test predictions, frozen manifest; all result numbers are generated macros. New descriptive error analysis on the frozen B4 predictions: Devanagari-script names leak 96.7% (of 660) vs Latin-script 4.1% (of 660); addresses: mean character coverage 47.2%, 41.9% fully uncovered; relaxed recall 71.1% vs exact 65.6%; all 45 leaked phones in one template (f11) where the ID rule absorbs "91"+number and omits "+".
- **Checks:** `python -I paper/check_paper.py` → OK (all cite keys exist, all refs resolve, all result macros defined, braces balanced, ASCII-only).
- **Not done / for the authors:** author/institution fields are EDIT placeholders; AI-assistance disclosure to be completed; the request to make text evade AI-detection tools was declined — authors should disclose AI use per policy and personally revise the text.
