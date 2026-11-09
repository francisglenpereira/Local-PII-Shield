# FINAL MASTER PLAN — Local-First Multilingual PII Detection & Sanitization for AI Prompts

> **Version:** 2.0 (consolidated execution baseline)  
> **Prepared:** 8 November 2026  
> **Status:** Approved *technical direction* for starting implementation; **not** an assertion that model integration, empirical findings, academic novelty, or advisor approval are complete.  
> **Audience:** Two-person final-year CSE team, faculty guide, Codex/Claude Code or another coding agent.  
> **This file is self-contained.** It supersedes the original v1.0 master plan and Claude's v1.1 revision for implementation. Preserve those as historical references, but follow **this file** when they disagree.

---

## 0. AGENT ENTRYPOINT — READ THIS FIRST

### 0.1 Exact initial instruction for a coding agent

```text
Read FINAL_MASTER_PLAN_Local_First_Multilingual_PII_Sanitizer.md fully before changing any files.
Treat it as the project's authoritative specification. Inspect the repository, the existing
rules-only POC if present, and the current test results. Do not claim a capability exists
unless you run and verify it.

Interview me systematically using AskUserQuestionTool if available, or short conversational
questions if not. Cover every still-open high-impact choice: faculty requirements, deadlines,
spoken/written Hindi competence, operating systems, UX, safety boundaries, reproducibility,
research-paper expectations, and technical tradeoffs. Do not re-ask settled decisions.
Record the responses in docs/DECISIONS.md. If a nonblocking item is unanswered, use the
explicit default in this plan, mark it PROVISIONAL, and keep building the agreed P0 slice.

Start with an audit of the existing POC. Then build one tested vertical slice at a time,
according to the dependency graph, acceptance criteria and gates in this document.
After each slice, state: files changed, commands actually run, test results, known limitations,
next step, and whether status is Designed / Implemented / Executed / Measured / Reviewed.

Never use a paid API, proprietary service dependency, actual user PII for training or demos,
surveys, on-site/field research, human-subject studies, cloud inference, or a model/dataset
without checked open-use licensing. Do not pretend synthetic-only results generalize to
real private prompts. Never invent benchmark scores, publication acceptance, or citations.
The app must work locally after its one-time installation/model download.
```

### 0.2 Authority hierarchy and working rules

1. **This final plan**, then `docs/DECISIONS.md` for subsequently approved choices, then tested code, then historical v1.0/v1.1 documents. The tested code describes *current behavior*, not permission to contradict the plan.
2. The owner's message authorizes **starting the technical implementation now**, including POC audit, repository cleanup, local infrastructure, rule engine, tests and scaffolding. It does **not** substitute for the team/advisor's academic submission decisions.
3. The user has explicitly settled **NO KANNADA**, **open-source/free project tools**, and **NO ground/field research or surveys**. Do not ask again about adding Kannada. Do not silently include it as a sample, test, dependency requirement, benchmark, screenshot, or future mandatory milestone.
4. For academic validity, **desk-based literature review** and **two team members' internal annotation checks** are permitted. Neither is a survey nor fieldwork. No volunteers, external annotators, clinical participants or collection of real prompts are necessary.
5. If an agent's interface lacks `AskUserQuestionTool`, it must **not invent calls** to it; use conversational interview questions and create the same decision log.
6. Use clear approval gates. For choices that are already fixed below, do **not** wait for further permission to implement. For irreversible academic scope choices (paper venue/requirements and registration) request actual team/guide approval.
7. Treat ALL test results, measurements, language proficiency claims and literature novelty claims as **unverified until the team produces evidence**.

### 0.3 Current project context — known versus unresolved

| Context | Current working value | Status |
|---|---|---|
| Academic work | Two-person final-year CSE research/engineering project | Reported in Claude v1.1; confirm in team decision log |
| Paper | Required | Reported; exact requirement still open |
| Machine A | Ryzen 7 7840HS, 16 GB RAM, RTX 3050 6 GB, Windows laptop | Reported, not independently measured here |
| Machine B | Intel i5-13420H, 16 GB RAM, RTX 3050 4 GB, Windows laptop | Reported, not independently measured here |
| Baseline device | CPU inference and evaluation on both laptops | Fixed architectural default |
| Product languages | English, Hindi (Devanagari), Hinglish (Romanized Hindi), mixed Devanagari/English | Fixed |
| Kannada | **Not included** | Fixed |
| Budget | No paid APIs/subscriptions, no new paid hardware | Fixed |
| Research data | Generated synthetic data, optionally separately licensed public **synthetic** data | Fixed |
| Ground research | None: no surveys, interviews of participants, field collection or deployment study | Fixed |
| Deployment | Localhost/offline after installation; no cloud inference | Fixed |
| Deadline | Unknown | Must resolve early |
| Irreversible registration date | Unknown | Must resolve early |
| Fluent Hindi reviewer inside team | Unknown | Critical scholarly-quality prerequisite |
| Faculty paper type/indexing and ethics sign-off | Unknown | Must ask advisor |

**Interpretation of “all tools open source”:** Every *required project software component and model* must have an open-source or clearly OSI-approved/permissive license. An existing proprietary host OS (e.g., Windows 11) is not a newly required project tool; all project commands must also work on a fully open-source Linux setup. Codex/Claude are optional coding assistants, **not** required software or runtime components; they are not open-source tools. If “even development assistants must be open source” is applied literally, simply use a normal editor/terminal and execute the plan manually or with an independently license-checked local coding tool. No proprietary coding assistant is necessary to complete the project.

### 0.4 Interview protocol — comprehensive, but focused

Ask **one small group at a time**, show tradeoffs, and record each answer. The agent should interview even for uncomfortable decisions, but not delay uncontested P0 tasks:

- **Round A: Academic constraints.** Project registration date, submission date, college format, paper required to be accepted/submitted/presented, mandated Scopus/IEEE or any venue category, advisor, permissible negative results, ethics sign-off, plagiarism/originality rules, artifact-report expectations.
- **Round B: Team reality.** Confirm 2 members, Hindi reading/writing competence, weekly time capacity, Windows/Linux versions, free RAM/disk, download bandwidth, division of responsibilities, frequency of joint reviews.
- **Round C: Definitions.** Whether to label named individuals in all contexts or only personal information in prompt context; which sample prompt scenarios (emails, support, study, business); how conservative redaction should be; postposition/name boundaries; whether postal codes require an address cue.
- **Round D: Product experience.** Desktop-first vs mobile-responsive (default responsive), dark/light (default neutral light), input size limit, warning banners, manual add/remove, keyboard interactions, confidence display, clipboard behavior, reset/clear, failure messaging, offline badge.
- **Round E: Engineering.** Python 3.11, FastAPI, React/TypeScript, CPU-only baseline, size of GLiNER model download, model local cache, integration strategy, performance budget, version locking, tests, package licenses, security review.
- **Round F: Data and science.** 4 slices, entity taxonomy, 3,000 generated records, dev/test 30/70 family-disjoint, challenge 300, count targets, annotation rubric, exact vs coverage metrics, significance/CI methodology, negative-control rate, model threshold policy.
- **Round G: Demo and release.** What to show to faculty, use of screenshots/video, whether to publish generator and no-PII samples, repository hosting, license attribution, release documentation, expected operating instructions.
- **Round H: Risks.** What counts as a stop condition, what to cut if deadline slips, what minimum product the team would defend, what is unacceptable to claim about privacy and novelty.

After the interview, write `docs/DECISIONS.md` with `Decision / Why / Owner / Approval / Date / Reopen trigger`. Do not endlessly interview or ask a question for which the plan or owner already supplies an answer.

---

## 1. FINAL PROJECT DEFINITION

### 1.1 Project title

**Local-First Hybrid PII Detection and Sanitization for English, Hindi, and Code-Mixed AI Prompts**

Short application name: **Local PII Shield** (working name; no trademark or novel-brand claim).

### 1.2 One-sentence problem

People paste text containing sensitive personal information into AI prompts; rule-based systems and general-purpose named-entity recognition can miss, mislabel or over-redact personal details in Hindi and code-mixed language. We will **detect candidate spans locally, allow humans to review them, and generate a sanitized prompt without sending the original text to a remote model**.

### 1.3 Product outcome

A user opens a **local web application**, pastes an English/Hindi/Hinglish/mixed-script prompt, clicks **Analyze**, reviews highlighted candidate entities, adds/removes/edits choices, then clicks **Sanitize & Copy** to obtain a privacy-reduced prompt. The application runs locally, does not automatically visit ChatGPT/Claude/any LLM API, and does not claim infallible removal of PII.

### 1.4 Research outcome

A reproducible **synthetic-data evaluation** of open local detection configurations under language/script, entity-class, difficulty and code-mixing slices, including a **hybrid rules + GLiNER** method and at least one ablation. The research contribution is *to be established* by comparing against current papers, not assumed from the title. With the paper required, literature validation and experimental integrity are deliverables from Week 1.

### 1.5 Non-negotiable success definition

**Engineering success:** An end-to-end offline-capable review-and-sanitize application that is tested, reproducible and explainable in a viva.  
**Research success:** Controlled, honestly reported comparison with frozen data and reasonable baselines, error taxonomy, runtime/uncertainty reporting, and a manuscript meeting advisor requirements.  
**Not promised:** 100% detection, state-of-the-art model, genuinely new NER algorithm, acceptance at any conference, protecting data after users copy it into external tools, or demonstrated effectiveness on real private user prompts.

---

## 2. OBJECTIVES, METRICS AND TRACEABILITY

| Objective | Required capability | Evidence / acceptance | Work packages |
|---|---|---|---|
| O1. Local processing | Text never sent to external API during app use | Offline browser/network test and localhost-only backend | W01, W02, W08 |
| O2. Structured detection | EMAIL, PHONE, ID_LIKE, POSTAL_CODE | Rule unit tests incl. Hindi cues and non-Latin digits | W03, W09 |
| O3. Contextual detection | PERSON and ADDRESS as best-effort | GLiNER adapter + documented label mapping; manual override | W04, W05 |
| O4. Safe span handling | Exact offsets, overlaps, placeholder replacement | Unicode, grapheme, overlap, collision tests | W03, W05, W09 |
| O5. Reviewable UX | Inspect/add/remove/edit candidate spans and sanitized preview | Product walkthrough + UI/API tests | W06 |
| O6. Fair benchmark | 4 frozen slices, family-disjoint split and blind challenge | Dataset manifests, hashes, validation scripts | W10, W11 |
| O7. Reproducible research | B0–B4, A1, CI, latency and error report | Experiment manifest and machine-specific outputs | W12, W13 |
| O8. Paper readiness | Closest-work comparison, scoped claims, limitations | 15+ directly reviewed papers + manuscript + guide approval | W14 |
| O9. Full OSS compliance | Every required package/model checks out | `docs/LICENSE_AUDIT.md` and third-party notices | W01, W15 |
| O10. Team handoff | A second team member can reproduce results | Clean bootstrap on both laptops with logged timings | W01, W15 |

**Performance aspirations, not promises:** EMAIL/PHONE automated recall >=95% each, POSTAL_CODE and ID_LIKE >=85% with context, PERSON/ADDRESS measured and reported without pass/fail threshold. Record false positives and leakage rates alongside recall. A missed aspiration is **not** a reason to fake results; it triggers a documented investigation and a decision on whether the claim must be weakened.

---

## 3. HARD CONSTRAINTS, NON-GOALS AND BUILD RULES

### 3.1 Required

- Only **free, open-source application libraries and open-license model weights**. License-verify direct and relevant redistributable dependencies; pin versions and model revisions. Model availability on a free website is **not** itself an open-source license.
- No paid inference, LLM API, closed OCR API, SaaS database, cloud deployment, subscriptions or externally hosted PII gateway.
- No surveys, field visits, real-user prompt collection, paid annotation, volunteers, external participant testing or on-ground research.
- **Synthetic data only** for required experiments. The team may evaluate publicly available *synthetic-only* benchmarks if licenses and records are checked; this is optional, not critical-path.
- CPU reference implementation must run on both 16 GB laptops. GPU is optional. Never design around 6 GB VRAM being required.
- Product language scope is four **slices**, not four distinct languages: (S1) English, (S2) Hindi in Devanagari, (S3) Romanized Hindi mixed with English (Hinglish), (S4) mixed Devanagari and English in one prompt.
- Zero Kannada-specific data, rules, UI promises, test cases or paper claims.
- No actual personal information in demos, committed fixtures, screenshots or publications. For in-format synthetic numbers, see the controlled data policy below.
- No rehydration of private values from external AI outputs in MVP. Do not automatically transmit a prompt to ChatGPT.
- Run locally at `127.0.0.1`, no remote debug hosts, no telemetry, no analytics scripts, no CDN, no auto-upload, no retained raw-prompt logs.
- Use deterministic algorithms wherever possible and log only **redacted aggregate** benchmark metadata.

### 3.2 Explicitly out of scope

Browser extensions, screen scraping ChatGPT pages, cloud syncing, mobile native apps, cross-platform installers, running as a public internet service, live phone validation, verified Aadhaar/PAN recognition, production compliance certification, collecting real prompts, evaluation with human subjects, generative local LLM prompts and Arabic/other language claims. No “we support 100 languages” marketing just because GLiNER describes multilingual support.

### 3.3 What “free” does and does not mean

Software licenses and local model use are free. Internet data, power, existing laptops and optional academic submission charges can still have costs. A publication venue with mandatory fees must be surfaced as a funding/blocker decision; do not pretend every paper venue is free.

---

## 4. RECOMMENDED FREE / OPEN-SOURCE STACK

The goal is few moving parts, not using every fashionable library.

| Layer | Locked/default choice | License / role | Required? | Implementation caveat |
|---|---|---|---|---|
| Language/runtime | Python 3.11 | PSF license; backend and evaluation | Yes | Choose compatible wheels; isolate `.venv` |
| HTTP API | FastAPI + Pydantic + Uvicorn | MIT-family open-source projects | Yes (after POC migration) | Bind loopback; disable request-body logs |
| Frontend | React + TypeScript + Vite | MIT / Apache 2.0 stack | Yes | Bundle all assets locally, no CDN |
| Rules | Python `re` + `unicodedata` (standard lib) | PSF | Yes | Normalize **matching copy only** |
| Grapheme checks (if needed) | `regex` Python package | Check/pin installed license/version | Optional | Browser `Intl.Segmenter` where supported; fallback to safe manual-selection limits |
| Multilingual NER | `urchade/gliner_multi-v2.1` via GLiNER + PyTorch CPU | Model and GLiNER package: Apache 2.0 | Required for target hybrid | ~1.16 GB safetensors weight; first download only; test real performance |
| Comparison baseline | Presidio Analyzer (+ needed local NLP model) | Community-owned MIT | Required unless documented install blocker | Baseline, not core sanitizer; baseline language limitations described |
| Synthetic data | Python stdlib + Faker `en_IN` where useful | Faker MIT | Yes | Prefer hand-built fictional names/templates; seed + provenance |
| Metrics | pandas, NumPy, scikit-learn; SciPy optional | Open-source | Yes | Use deterministic scripts, no hosted notebooks required |
| Tests | pytest, pytest-cov, Ruff; Playwright optional | Open-source | Yes | E2E browser testing can be cut if behind |
| Packaging/locking | `pip-tools` or `uv` with pinned lock; npm lockfile | Open-source | Yes | Choose one Python locking tool, not both |
| Local revision control | Git; VSCodium or another open-source editor | Open-source | Yes | Hosting is optional and not required |
| Browser | Mozilla Firefox or Chromium | Open-source | Yes for UI test | Test localhost-only traffic |
| OS | Linux distribution for fully OSS setup; existing Windows supported | Windows is **not** OSS | Either | No Windows-only proprietary build requirement; PowerShell 7 is open-source |

**Important license distinction:** `urchade/gliner_multi-v2.1` is Apache-2.0. The older `urchade/gliner_multi` model is listed as CC-BY-NC-4.0 and is **forbidden under our stricter open-source-only policy**. Model IDs are not interchangeable. Treat future alternative checkpoints as unapproved until their **individual model card and weights license** are checked.

**Presidio ownership:** Presidio transitioned to community governance under Data Privacy Stack and remains MIT-licensed. Older `microsoft/presidio` references exist; the authoritative repository is `https://github.com/data-privacy-stack/presidio`.

**Tool-chain fallback:** If React tooling creates unreasonable friction, retain the tested dependency-free prototype UI temporarily while implementing the API and benchmarks. Do **not** drop accessible review UX. If the official GLiNER checkpoint is slow, measure and optimize length/windowing first; switching to a different model requires a license audit and written experiment update.

### 4.1 Verifiable source-of-truth URLs (reviewed 8 Nov 2026)

- GLiNER repository/documentation: `https://github.com/urchade/GLiNER` and `https://github.com/urchade/GLiNER/blob/main/docs/intro.md`
- Specific allowed model card: `https://huggingface.co/urchade/gliner_multi-v2.1`
- Presidio repository: `https://github.com/data-privacy-stack/presidio`
- Presidio analyzer/custom recognizers: `https://microsoft.github.io/presidio/analyzer/` and `https://github.com/data-privacy-stack/presidio/blob/main/docs/analyzer/adding_recognizers.md`
- GLiNER length/windowing caveats: `https://github.com/urchade/GLiNER/blob/main/docs/usage.md`
- Closest papers: `https://aclanthology.org/2026.emnlp-industry.204/` (REDACT), `https://aclanthology.org/2026.acl-long.227/` (PII-Bench)

Record exact package versions, dependency licenses, model revision SHA, download hashes and official links in `docs/LICENSE_AUDIT.md`; verify again on install and before public release.

---

## 5. CURRENT STARTER REPOSITORY: WHAT IS / IS NOT BUILT

There is an existing **v0.1 proof-of-concept** ZIP, `Local_PII_Shield_POC_v0.1.zip`, with a local Python HTTP server (`pii/server.py`), deterministic rules and redaction (`pii/core.py`), plain-JavaScript UI (`web/`) and `tests/test_core.py`.

**Reported prior execution:** 12 Python core tests and HTTP smoke tests passed in the previous prototyping environment. **They have not been repeated on the two owners' laptops**, and they do not establish real-world effectiveness. Treat tests as runnable evidence only after rerunning them.

**Existing endpoints:** `GET /health`, `POST /analyze`, `POST /sanitize`, and static files at `/`, `/app.js`, `/style.css` (port 8765). **These are NOT yet the future `/api/v1/*` FastAPI endpoints.**

**POC limitations:** No GLiNER, no Presidio B1, no proper benchmark, no model manager, no group-disjoint dataset, limited rule-only PERSON recognition, no full ADDRESS detection, no React UI, no full security review, not measured on user hardware. A rules-only pass is not evidence that the hybrid plan works.

**POC migration strategy:**

1. Snapshot the ZIP contents in a baseline commit/tag (`poc-v0.1-import`) and record test output.
2. Preserve the rule engine's tested behaviors while migrating into `backend/app/`; do not perform a large rewrite blindly.
3. Write characterization tests against original outputs before changing scoring/priority.
4. Replace HTTP server and JS UI in controlled slices. Keep tests passing.
5. Fix known design limitations: human manual override must not be silently discarded by automatic label priority; no raw PII in exception outputs; Unicode and placeholder collision behavior must have explicit invariants.
6. Do not assume `README.md` of the old prototype is documentation for the final React/FastAPI version.

### 5.1 Run the existing POC *as it is* (commands that actually correspond to v0.1)

From the directory containing the `pii/` package:

```powershell
python -m unittest discover -s tests -v
python -m pii.server
```

Open `http://127.0.0.1:8765` on the same machine. No external account required. The commands for the future architecture below do not apply until those files have been created.

---

## 6. FINAL SYSTEM ARCHITECTURE

### 6.1 Architectural style

A **local modular monolith** with two development processes in dev mode and optionally one local server serving a compiled web bundle in demo mode. No database needed for prompt contents. No persistence for live prompt data. Dataset/results are offline research files, not user content.

```text
           Browser (Firefox/Chromium; loopback only)
         ┌──────────────────────────────────────────┐
         │ React + TypeScript interface             │
         │ paste -> analyze -> highlight -> review  │
         │ -> sanitize -> preview -> copy           │
         └───────────────────┬──────────────────────┘
                             │ HTTP JSON on 127.0.0.1
                             v
         ┌──────────────────────────────────────────┐
         │ FastAPI request boundary                 │
         │ schema / size limit / CORS / no logging  │
         ├──────────────────────────────────────────┤
         │ Analyzer                                │
         │   ├─ B2 local regex/context recognizers │
         │   └─ B3 local GLiNER CPU adapter         │
         │         window -> predict -> offset map  │
         │   └─ B4 hybrid reconciler                │
         ├──────────────────────────────────────────┤
         │ Review-span validator                    │
         │ Reversible labels? NO                    │
         │ Sanitizer: accepted spans -> placeholders│
         └──────────────────────────────────────────┘

         Separate OFFLINE research command-line pipeline:
         synthetic generator -> frozen dataset + manifest
         B0 / B1 / B2 / B3 / B4 / A1 evaluations
         metrics + confidence intervals + latency + figures

         B1 Presidio is an evaluation baseline, not in the default UI core.
```

### 6.2 Module responsibilities

- **Transport:** parse requests, validate, enforce maximum text length and allowed modes, return errors with no raw text; separate CORS for dev and production.
- **Rules:** email/phone/ID/postal patterns; cue proximity; Unicode digit matching copy; conditional acceptance and calibrated descriptions (rule heuristics are **not** probabilities).
- **Model adapter:** one-time local load, ready/error state, bounded-length inference, output mapping, CPU measured latency, no automatic remote fallback.
- **Reconciliation:** stable canonical entity schema, precedence, overlap resolution, deduplication of chunk boundary hits, independent user-reviewed final spans.
- **Sanitization:** contiguous original-text spans, consistent placeholders, replacement only after explicit user action; may mask generic PII without correctly identifying its class but metrics distinguish those cases.
- **Front end:** highlight original text safely, keyboard-accessible correction, checkboxes/toggles, clear warnings and copy, no sensitive browser storage.
- **Research CLI:** static dataset ingestion/generation, grouping, offline benchmark, metrics, bootstrap, plots and artifacts.
- **Configuration:** fixed approved model ID and revision, pipeline modes and thresholds, relative cache paths, process-local switches.

### 6.3 Invariants (breaking these is a blocker)

1. Model/rule returns spans in **Python Unicode code-point offsets**, 0-indexed half-open `[start, end)` of the **original** string.
2. `text[start:end]` always equals the exact original substring behind the candidate span.
3. Do not NFC/NFKC/transliterate/lowercase the original before offset output. For digit matching use a **1:1 positional normalization copy**, and test that lengths and indices remain equal.
4. JS `String` indices use **UTF-16 code units**; convert from code points, and test round trips including emoji/surrogate pairs. Grapheme clusters matter when users select spans manually.
5. Every candidate has `start`, `end`, `label`, `source`, `score` (score is source-specific heuristic, not shared calibrated probability) and stable short ID; never return original entity values separately unless needed for UI rendering from the already-local input.
6. Reject malformed/negative/reversed/out-of-range spans. Sanitize accepted, **nonoverlapping** spans only. Manual edits are reviewed by the user and must have explicit precedence.
7. Replacement occurs **right to left**, so earlier offsets remain valid. Generate placeholders that cannot collide with literal placeholders already in input.
8. Live requests are **memory-only**. No persistence, prompt body logging, cookies, browser localStorage, external styles, fonts, trackers or model-inference network requests.
9. Never call external services to classify or validate identity numbers. Do not claim identity verification.
10. **Never block the rules+review UI solely because the model cannot load.** Show a prominent degraded-mode warning and keep the local review tool usable. Research target B4 remains incomplete until model works.

### 6.4 Threat model

| Threat / mistake | Mitigation | Residual limitation |
|---|---|---|
| Raw prompt sent to network | localhost-only + browser network audit + offline functional test | OS/browser extensions might have separate network behavior |
| Sensitive request logs | redact/disable API access logs and error traces containing text | Clipboard/OS history remains external |
| False negative | human review, editable spans, evaluation of leakage | User can still miss an entity |
| False positive | preview/undo, unselect spans, false-positive tests | A user may accept unnecessary redaction |
| HTML/script injection in prompt | render original/recognized spans with safe text nodes, never `innerHTML` from user content | Browser vulnerabilities outside scope |
| Chunk boundary miss | overlap windows, offset tests, dedupe; disclose limits | Large inputs remain harder |
| Placeholder collision | reserved prefix and collision scan | AI may still interpret placeholders differently |
| Model supply-chain compromise | exact model ID/revision, safetensors, checksum, license audit | Trust in downloaded packages still needed |
| Accidental training/test contamination | family-disjoint manifest and frozen test hashes | Synthetic generator biases remain |
| Unsafe public release of numbers | restrict examples, publish generator without private generated-number dumps | Some generated valid-format values could coincide with real numbers |

**Default deployment:** local-only student research prototype, not a security-certified product. Display privacy limitations in `About` and before copying.

---

## 7. REPOSITORY STRUCTURE AND DOCUMENT CONTRACT

The following is the **target** tree. It does **not** all exist in v0.1. Create it iteratively, keep historical POC in a tag, and avoid empty boilerplate for months.

```text
local-pii-shield/
├─ AGENTS.md                      # short agent rules and entrypoint to this plan
├─ README.md                      # setup / run / FAQ / limitations
├─ LICENSE                        # team's chosen OSS code license (default MIT)
├─ THIRD_PARTY_NOTICES.md         # package/model credits and licenses
├─ .gitignore
├─ docs/
│  ├─ FINAL_MASTER_PLAN.md        # exact copy of this authoritative plan
│  ├─ DECISIONS.md                 # signed scope and defaults
│  ├─ STATUS.md                    # evidence ledger, not wish list
│  ├─ POC_REPORT.md                # 7-day feasibility gate
│  ├─ LICENSE_AUDIT.md
│  ├─ THREAT_MODEL.md
│  ├─ ANNOTATION_GUIDE.md
│  ├─ ROMANIZATION_POLICY.md
│  ├─ DATA_CARD.md
│  ├─ EVALUATION_PLAN.md           # fixed before test runs
│  ├─ LITERATURE_MATRIX.md
│  ├─ PAPER_OUTLINE.md
│  └─ VIVA_SCRIPT.md
├─ backend/
│  ├─ pyproject.toml               # package and test metadata
│  ├─ requirements.in              # or uv project metadata
│  ├─ requirements.lock            # generated/locked dependencies; name per chosen tool
│  ├─ app/
│  │  ├─ main.py                    # FastAPI app, static serving optional
│  │  ├─ api/schemas.py             # Pydantic request/response schemas
│  │  ├─ api/routes.py
│  │  ├─ config.py
│  │  ├─ detection/types.py
│  │  ├─ detection/rules.py
│  │  ├─ detection/context.py
│  │  ├─ detection/gliner_adapter.py
│  │  ├─ detection/chunking.py
│  │  ├─ detection/hybrid.py
│  │  ├─ detection/presidio_baseline.py  # research only
│  │  ├─ privacy/sanitizer.py
│  │  └─ privacy/validate.py
│  └─ tests/
│     ├─ unit/
│     ├─ api/
│     ├─ unicode/
│     ├─ privacy/
│     └─ model/
├─ frontend/
│  ├─ package.json
│  ├─ package-lock.json
│  ├─ index.html
│  ├─ src/
│  │  ├─ App.tsx
│  │  ├─ api/client.ts
│  │  ├─ components/PromptEditor.tsx
│  │  ├─ components/EntityReview.tsx
│  │  ├─ components/SanitizedPreview.tsx
│  │  ├─ components/PrivacyNotice.tsx
│  │  ├─ utils/offsets.ts
│  │  ├─ utils/graphemes.ts
│  │  ├─ types.ts
│  │  └─ styles.css
│  └─ tests/
├─ research/
│  ├─ generate_dataset.py
│  ├─ make_splits.py
│  ├─ validate_annotations.py
│  ├─ run_benchmarks.py
│  ├─ evaluate.py
│  ├─ bootstrap_ci.py
│  ├─ benchmark_latency.py
│  ├─ plot_results.py
│  ├─ configs/                  # frozen model, thresholds, prompts, random seeds
│  ├─ templates/                # fictional data templates, not user prompts
│  ├─ challenge/                # teammate-authored, frozen separately
│  └─ tests/
├─ data/
│  ├─ synthetic_public_examples/  # only deliberately safe examples
│  ├─ manifests/                  # counts, hashes, split IDs
│  └─ private_generated/          # Git-ignored locally generated files
├─ results/                       # Git-ignored raw; sanitized aggregates for release
├─ scripts/
│  ├─ bootstrap.ps1
│  ├─ bootstrap.sh
│  ├─ check_licenses.py
│  ├─ check_offline.ps1
│  ├─ run_tests.ps1
│  └─ reproduce_paper.ps1
└─ paper/
   ├─ manuscript.md               # or approved venue template later
   ├─ references.bib
   ├─ figures/
   └─ tables/
```

Every docs file may start as a concise skeleton but must contain a **real owner, status, and next action**. No faux completed checkmarks.

---

## 8. DETECTION LOGIC — IMPLEMENTATION SPECIFICATION

### 8.1 Entity taxonomy (exact six labels)

| Label | Detection meaning | Boundaries | Notes |
|---|---|---|---|
| `EMAIL` | email-like account string | include full address; no punctuation after it | Use a conservative email pattern, avoid double-labeling name inside email |
| `PHONE` | mobile/contact-number-like text | include `+91` if present and formatting | Support Devanagari digits via 1:1 normalized matching copy |
| `PERSON` | named individual in personal context | exclude honorific and adjoining postpositions | Rule cue + NER; errors anticipated |
| `ADDRESS` | address-like span containing personal address cues | include street/house/location tokens belonging to address | A city alone is *not* a personal address |
| `POSTAL_CODE` | six-digit Indian PIN-like string in address context | exact digits, context required | Postal code is not intrinsically private; our *policy* treats it as address-related when contextual |
| `ID_LIKE` | identity-identifier-like number/format in explicit context | formatted entire token | No claim to validate real Aadhaar, PAN, etc. |

**Not included:** generic LOCATION, generic ORG, dates-of-birth, bank cards, URLs, password storage, biometric data, or clinical metadata. They may be in threat disclosures/future work but are not silently added to gold labels.

### 8.2 Processing stages

```text
raw text
  -> validate size/type + preserve immutable original
  -> B2: rules scan, match-copy normalization, cue/context verification
  -> B3: window raw text for GLiNER CPU inference
        -> map each returned span to original code-point offsets
        -> verify `text[s:e]` matches proposed entity surface
  -> canonicalize types and sources
  -> B4: deterministic hybrid reconciliation (explicit precedence)
  -> return *proposals*, not automatic irreversible redaction
  -> UI displays proposals and confidence caveats
  -> user accepts/rejects/adds/edits spans
  -> sanitizer validates selected ranges and replaces in reverse order
  -> UI previews/copies final sanitized prompt
```

### 8.3 Rule engine

- EMAIL: strict-ish local syntax detector. Test Unicode in local part and avoid consuming terminal punctuation. Do not claim full RFC compliance.
- PHONE: detect Indian-format 10-digit phone numbers, optional `+91`, spaces and hyphens. Do **not** convert original text. Use normalized digits matching copy, reject obvious dates, account numbers and overlaps where high-confidence ID cue indicates an ID. Preserve inclusive `+91` span and validate boundaries.
- POSTAL_CODE: a six-digit pattern plus cue in a bounded neighborhood (`PIN`, `pincode`, `postal`, `पिन`, `पिनकोड`, address words). Do not mark arbitrary six-digit amounts.
- ID_LIKE: contextual forms like `aadhaar`, `aadhar`, `आधार`, `ID`, `PAN`, `पहचान`. Treat format variants as `ID_LIKE`. No real identifier lookups and no assurance a random string is issued/valid. A clearly fictional 12-digit identifier with forbidden real-ID prefix is permitted in public samples, but do not claim exact Aadhaar detection based on invalid values.
- PERSON: safe cue examples `my name is`, `मेरा नाम`, `mera naam`, `my friend is`; rule-only names should be conservatively labeled and the NER stage should handle less explicit mentions.
- ADDRESS: explicit location/address cue + NER spans and nearby number/street tokens, conservative heuristic with documented ambiguities. Do not assume a single `Bengaluru` is personal data.
- Hindi cue vocabulary: maintain tested phrase tables, versioned separately from gold templates; any expansion after dev observations cannot alter locked tests.
- For each rule, define failure cases as well as positive fixtures.

### 8.4 GLiNER adapter

Model: exact ID `urchade/gliner_multi-v2.1`; **record model revision and use the safetensors file**, no unvetted remote code execution (`trust_remote_code=False` where the loader permits) or dynamic API fallbacks.

**Proof of concept** (adapt to installed GLiNER API; not a claim the model is already downloaded):

```python
from gliner import GLiNER
model = GLiNER.from_pretrained("urchade/gliner_multi-v2.1")
entities = model.predict_entities(
    "Mera naam Sita hai. Email demo@example.invalid par likho.",
    labels=["person", "address", "phone number", "email", "postal code", "national id number"],
    threshold=0.5,
)
```

**This illustrative model call is not measured evidence of Hindi/Hinglish accuracy.** Keep valid-format synthetic phone inputs local and unpublished; they are not needed in public documentation.

- Map model labels to the six canonical labels explicitly. Unknown labels are ignored, not silently cast to PERSON.
- Model score is **not** directly comparable to rule confidence. Reconciliation first uses entity type/source policy and validation; model threshold comes from dev-only tuning.
- Model may miss Hinglish; report raw GLiNER outcomes separately from hybrid.
- Run batch size **1**, CPU primary. Log model load time separately from warmed steady-state latency. After the first approved download, resolve weights from a pinned **local snapshot directory**, set Hugging Face/Transformers offline environment flags, and verify an actual network-disconnected inference run.
- If the model download is too large for a laptop, use local shared approved cache/install, do not secretly replace with a cloud inference endpoint.

### 8.5 Input length and chunking

- **Research dataset max:** 1,000 Unicode code points per prompt; record distribution (median, p95, max). This is a design choice, not claim about model max token length.
- **App initial max:** 10,000 code points; API byte cap (e.g. 64 KiB or proportionate safe limit) and explicit errors. Huge prompts should be rejected gracefully rather than truncated silently.
- GLiNER token limits are not identical to character counts. Build overlapping **token/word-safe windows** according to the loaded checkpoint's documented limit; prefer sentence and whitespace boundaries without breaking user text.
- Window metadata: `window_start_cp`, `window_end_cp`; remap predicted local spans by adding `window_start_cp`; verify substring and dedupe near edges.
- Test an entity wholly inside, straddling, and duplicated across windows; test Devanagari combining marks and emoji adjacent to boundaries.

### 8.6 Deterministic overlap/reconciliation policy

1. Validate all proposed `EntitySpan` records and sort by original offsets; dedupe identical class/range from different sources into one proposal with provenance tags.
2. **Manual reviewed choices take precedence** over automatic proposals at final sanitization. A user can explicitly reject or reselect candidate spans; don't quietly reinstate rejected spans because a model score is high.
3. Before review, an `EMAIL` including its `@` outranks nested `PERSON`; a high-context `ID_LIKE` outranks numeric PHONE when spans collide; `ADDRESS` may subsume a nested `POSTAL_CODE` (define the policy and avoid counting the same text twice). Use a deterministic priority table and tests.
4. For partially overlapping entity candidates, choose the safer complete span for proposals but show a **review warning** rather than silently hiding ambiguity.
5. Explicit user-selected spans must be nonoverlapping (or unioned with clear UI explanation) before sanitize. No double masking.
6. Stable ordered placeholder scheme `[PII_EMAIL_1]`, `[PII_PERSON_1]`, etc. If literal prompt contains such placeholders, choose a collision-free alternative prefix and confirm it is absent before replacing.
7. No reverse mapping/rehydration in the app. User retains original in the editor until clearing; never store a hidden plaintext copy in localStorage.

---

## 9. API CONTRACT — FREEZE AFTER P0

The following is **target FastAPI v1**, not the old POC API. Use Pydantic and generate an OpenAPI spec automatically.

### 9.1 `GET /api/v1/health`

```json
{
  "status": "ok",
  "local_only": true,
  "app_version": "0.2.0-dev",
  "engine": "rules_only",
  "model_ready": false
}
```

`app_version` and `engine` are illustrative. Return actual values. Never include device serials, paths or user data.

### 9.2 `GET /api/v1/model-status`

```json
{
  "model_id": "urchade/gliner_multi-v2.1",
  "state": "not_installed",
  "device": "cpu",
  "offline_runtime": true
}
```

Allowed `state`: `not_installed`, `loading`, `ready`, `error`. Errors must not reveal raw prompt text.

### 9.3 `POST /api/v1/analyze`

**Request:**

```json
{
  "text": "My name is [fictional name] and email demo@example.invalid",
  "mode": "hybrid",
  "include_explanations": true
}
```

`mode`: `rules`, `ner`, `hybrid`; default `hybrid` only if model ready, else return explicit degraded mode. Never silently label rules-only output “hybrid”.

**Response:**

```json
{
  "engine_used": "rules",
  "requires_review": true,
  "entities": [
    {
      "id": "e0001",
      "start": 38,
      "end": 58,
      "label": "EMAIL",
      "score": 0.99,
      "sources": ["rules"],
      "explanation_code": "email_pattern"
    }
  ],
  "warnings": ["Local detection is imperfect. Verify the highlighted spans."]
}
```

**Critical:** offsets `38` and `58` above match the shown sample string under Python Unicode code-point indexing. The implementation must still derive and validate offsets programmatically for every different input.

### 9.4 `POST /api/v1/sanitize`

```json
{
  "text": "Email demo@example.invalid please",
  "accepted_spans": [
    {"start": 6, "end": 26, "label": "EMAIL", "source": "reviewed"}
  ]
}
```

**Response (example):**

```json
{
  "sanitized_text": "Email [PII_EMAIL_1] please",
  "redacted_count": 1,
  "mapping": [
    {"label": "EMAIL", "start": 6, "end": 26, "placeholder": "[PII_EMAIL_1]"}
  ],
  "warning": "Check the output before sending it to any AI service."
}
```

Mapping **must not include plaintext entity content**. A mapping with start/end into a known original prompt does not add a new plaintext copy but should still be treated as sensitive internal metadata and not logged. Invalid/out-of-range spans yield a generic 422 without raw input echo. Sanitization uses the **reviewed selection**; it does not redetect behind the user’s back.

### 9.5 API behaviors and test matrix

- HTTP 400/422 for malformed JSON, unexpected labels, invalid spans, invalid mode, invalid UTF-8; 413 for body > limit; 503 for requested model not installed; 500 generic for unexpected exceptions with a local error code, not prompt text.
- No arbitrary CORS; in dev only explicitly trusted localhost frontend origin; no credentials/cookies.
- Request timeout and defensive limits around model inference; avoid unbounded processing and excessive concurrency.
- Header controls: `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy` for served frontend; do not put prompt in URLs/GET query string.
- Tests for API mode reporting, repeated same prompt, empty text, all-NoPII input, invalid selected spans, collision, model-load failure, offline mode, punctuation, and multilingual Unicode.

---

## 10. UI/UX SPEC — HUMAN-IN-THE-LOOP IS THE CORE

### 10.1 Screens and navigation

**Single-page product UI** with (A) editable original prompt, (B) analysis status, (C) highlighted candidates and entity review list, (D) sanitized preview, (E) Copy Sanitized, Clear and About/Privacy. Secondary navigation is optional; do not spend the first month on dashboards/animations.

Main user journey:

1. On start show **Offline/local processing** badge **only when verified ready**, and an honest notice: “Automatic detection can miss sensitive information; review before sharing.”
2. User types/pastes text. Prompt is held in React state (memory only).
3. Click **Analyze**. Show model status and engine actually used. Highlight candidates without rendering user-controlled HTML.
4. Entity panel shows type, selected/unselected, source `rules/model/hybrid/manual`, span preview, short reason, and user controls **accept**, **reject**, **change label**, **edit range**, **add missed span**.
5. For manually selected text in JS, use code point/UTF-16 helpers and grapheme-aware safe selection or an explicit range editor. Users must not accidentally split Devanagari combining marks.
6. Click **Sanitize**; preview output with placeholders; verify warning. Copy only on explicit click; clipboard write failures handled, with a manual select-copy fallback. Clipboard might be retained by the operating system; warn.
7. Click **Clear** resets editor, candidates, mapping, preview, UI clipboard permission state (but cannot clear OS clipboard history), and does not make a network call.

### 10.2 Accessibility / quality

Responsive for laptop and modest mobile width; readable Devanagari font stack using **system fonts only** or bundled openly licensed fonts after audit. Keyboard navigation, sensible tab order, high-contrast focus outlines, labels, ARIA state for selectable entities, non-color-only indicators, visually distinguish false positives, screen reader announcements for results. No automatic clipboard access on load. Use status/alert messages for degraded mode and errors.

### 10.3 State machine

`idle -> editing -> analyzing -> review_ready -> reviewed -> sanitized -> copied`; with `loading_model`, `error`, `rules_only_fallback` substates. Changing original prompt invalidates all previously computed spans and sanitized output; stale spans must never be applied to different text.

### 10.4 Demo examples

Use deliberately fake domains like `demo@example.invalid`; use clearly illustrative names and **non-routable/fictional values** for public screenshots when possible. When testing realistic-format phone detection, keep generated values **local and unpublished**. An example involving an invalid number that the rule deliberately does not detect must be labeled as a negative control, not a successful detection demo.

---

## 11. SYNTHETIC DATASET: NO FIELD RESEARCH

### 11.1 Dataset size and corrected arithmetic

Generate **3,000 prompts**, divided into 4 **core slices × 750 prompts** each:

| Slice | Description | All generated | Target dev (30%) | Target test (70%) |
|---|---|---:|---:|---:|
| S1 | English text | 750 | 225 | 525 |
| S2 | Hindi in Devanagari | 750 | 225 | 525 |
| S3 | Hinglish / Romanized Hindi + English | 750 | 225 | 525 |
| S4 | Hindi Devanagari + English mixed in one prompt | 750 | 225 | 525 |
| **Total** | | **3,000** | **900** | **2,100** |

**Correction to Claude v1.1:** The test set contains **approximately 525 records per slice**, **not 130**. The actual family-disjoint split may deviate from these exact numbers; if necessary, prefer group integrity over hitting exact count targets and report actual counts.

Separately create **300 challenge prompts**, authored with meaningfully different templates by the teammate who did *not* implement the rules, before viewing rule vocabulary. Keep challenge out of 3,000 and do not tune against it. Nominal final benchmark: 3,000 development/test + 300 blind challenge, subject to actual accepted annotations.

### 11.2 Split design and anti-leakage

- Define `template_family_id`: common underlying prompt structure. Rendered language variants and paraphrases arising from a family belong to the **same split**; never split translations/cognates across dev/test.
- Split **by family**, stratifying as feasible across S1–S4 and common classes. Reserve 30% families for development threshold tuning, 70% for locked test; no model training in required core design.
- Seed RNG, record generator version, source commit SHA, split manifest, SHA-256 file hashes, dataset counts, class/slice counts; freeze test and challenge before tuning.
- After freeze, run official test **once per declared experiment version**. Error analysis is allowed but subsequent changes require a new experiment ID and must not be presented as untouched holdout results.
- If stretch fine-tuning approved, carve an isolated training fraction **from dev families** only; do not silently reuse test or challenge.
- Keep **~20% no-PII negatives per slice**. Track positives by entity label and prompt length/difficulty.
- Target **>=100 gold entities per class in pooled test** where realistic, with transparent denominators; never fake counts by duplicating near-identical examples. Target diversity of contexts rather than sheer generated volume.

### 11.3 Data scenarios (all fictional)

Emails and support messages, scholarship applications, generic résumés, delivery-address examples, simple academic administration prompts, travel/support conversations, brief summaries and mixed-language chat. Avoid medical records, minors' actual data, real identity lists, or scraped social media.

Controlled perturbation dimensions:

- Script language S1–S4.
- Entity type(s), 0/1/multiple entities; repeated mentions.
- Cue absent/present, cue distance, non-PII numeric distractor.
- Honorifics, Hindi postpositions, names adjacent to punctuation.
- Non-Latin digits for numeric types (e.g. Devanagari), separated from spelling-script analysis.
- Code-mixing ratio and location of English phrase.
- Transliteration spellings from fixed `docs/ROMANIZATION_POLICY.md` (e.g. `naam`, `nam`, `meraa`) as **specified variants**, not arbitrary invented spellings.
- Whitespace, separators, punctuation, emojis, zero-width joiners, grapheme edges.
- Length bin and chunk boundary cases.
- Never use uncontrolled mass paraphrasing that makes gold spans impossible to trust.

### 11.4 Annotation schema

Each JSONL row represents one prompt, with **all gold entity offsets pointing to raw text as originally generated**:

```json
{
  "record_id": "s3-f0021-r03",
  "template_family_id": "f0021",
  "slice": "S3",
  "text": "Mera naam Sita Rao hai. Email demo@example.invalid.",
  "gold": [
    {"start": 10, "end": 18, "label": "PERSON"},
    {"start": 30, "end": 50, "label": "EMAIL"}
  ],
  "difficulty": ["romanized_cue", "two_entities"],
  "split": "test",
  "synthetic": true,
  "generator_version": "1.0"
}
```

**Important:** The shown `start/end` values match this illustrative literal, but all generated offsets must be **computed and verified** automatically; never hardcode example positions. Dataset validation must enforce `text[start:end]` equals intended gold surface, sorted nonoverlap (except explicitly allowed nested policy, which we avoid for MVP), known label names, unique IDs, and no duplicate family crossing splits.

Recommended generator code sets offsets at the time it inserts marked synthetic entity values; then it emits plain text and validates spans. **Never infer gold offsets afterward from naive `.find()`** when values repeat.

### 11.5 Mandatory annotation guide

Write `docs/ANNOTATION_GUIDE.md` **before generation**:

- `PERSON`: include only name, exclude `Mr.`, `Dr.`, `श्री`, `-ji`, Hindi postpositions such as `ko`, `ne`, `ka`, `ki`. Treat compound names consistently.
- `EMAIL`: full address only; names nested within email do not receive independent label.
- `PHONE`: include country code and internal separators if present; do not include preceding cue words.
- `ADDRESS`: contiguous address expression when possible; city alone is not sensitive, but city **inside personal address** may be included. Avoid crossing sentence boundaries.
- `POSTAL_CODE`: label when associated with address/postal cue, not every arbitrary six-digit number.
- `ID_LIKE`: identifier token only in explicit ID context; never interpret as verification of government-issued ID.
- Repeated mentions: annotate each mention independently.
- Two names joined by `and`/`aur`: annotate each separately.
- False positive policy: product/business names that resemble people require context-based adjudication.
- If ambiguity cannot be resolved, label `ambiguous` in QC metadata and **exclude from strict test** until adjudicated; report exclusion counts.
- Define exact matching on **original code-point offsets**. Hindi combining characters and source scripts must never be mangled by annotation tools.

Both team members must inspect a stratified pilot set of at least 100 Hindi/Hinglish prompts and reconcile disagreements. This is **internal research quality assurance**, not a survey. If neither member can competently read Hindi, **do not claim independently human-verified Hindi labels**; address that blocker before irreversible registration, e.g., restrict claims to programmatically exact structured entities and mark language quality limits in the paper. Do not recruit external participants just to rescue the evaluation.

### 11.6 Fictional entity values and publication policy

- Emails: `example.invalid` or documented reserved example domains; no deliveries, no SMTP checks.
- Names: invent synthetic placeholders; real people may coincidentally share names, so never claim every generated name is globally unassigned.
- Phones: format-valid randomly generated Indian numbers **can coincidentally be real**. Use local generated values only, do not dial them or publish raw records; maintain a separate clearly non-routable public **demonstration** set for tutorials. Do not publish a fixed seed plus public generator in a way that simply reconstructs the full private generated numbers without consideration.
- Aadhaar/PAN-like identifiers: use **clearly non-valid/format-only** demo values wherever possible; synthetic `ID_LIKE` benchmark examples must be described as patterns, not issued or checksum-valid IDs. Never validate an individual's identity.
- Postal codes: a code may map to a real area; avoid pairing with actual private addresses.
- Release the **generator and schema**, small reviewed no-risk examples, aggregate metrics, and split statistics/hashes. Reconsider release of raw generated records after advisor/license/ethics audit.
- Do not scrape real user prompts, pull Gmail contents, copy university contact lists, or ask people to submit examples.

### 11.7 Data card

`docs/DATA_CARD.md`: purpose, generation rules, language slices, volume, annotation policy, non-Latin digit handling, synthetic provenance, optional LLM drafting usage (if no external user data), sources/license, split methodology, known realism weaknesses, exclusions, prohibited misuse, and privacy/release limitations. No promise of broad population representativeness.

---

## 12. EVALUATION AND RESEARCH EXPERIMENTS

### 12.1 Research questions (required)

- **RQ1:** On the controlled synthetic dataset, how do entity-level precision/recall/F1 and entity-leakage rates change across S1–S4 for free local detection approaches?
- **RQ2:** Does the rules+NER hybrid B4 improve *measured* leakage coverage over either component alone, and what precision/false-positive/latency tradeoff does it impose?

**Not core RQs:** prompt answer utility with a cloud LLM, learned calibration, new transformer architecture, universal privacy compliance, real-user generalization. A third RQ on Romanization spelling perturbations can be added only after the core experimental matrix is complete and paper overlap is reviewed.

### 12.2 Fixed experiment matrix

| ID | Description | Required? | Code path |
|---|---|---|---|
| B0 | Naive regex, no language/context cues | Yes | `research/baselines/naive_rules.py` |
| B1 | Presidio configured baseline, with explicitly stated language capabilities | Yes, unless documented technical blocker and advisor-approved alternate comparator | `detection/presidio_baseline.py` |
| B2 | Team's rules + context detector | Yes | `detection/rules.py` |
| B3 | GLiNER multilingual v2.1 CPU only | Yes for research target | `detection/gliner_adapter.py` |
| B4 | Hybrid B2+B3 with deterministic reconciliation | Yes for research target | `detection/hybrid.py` |
| A1 | B4 minus context disambiguation | Yes (one ablation) | Config flag / separate experiment |
| A2 | Hybrid with dev-tuned thresholds | Optional | Only if core complete |
| A3 | Additional transliteration augmentation/fine-tuning | Stretch, not needed for MVP | Separate preregistered study |

**Fairness:** All methods process the same original frozen test IDs under documented parameters. If B1 lacks Hindi support, record it as **coverage limitation** and do not use it as a straw-man claim that baseline is worse for a language it does not advertise. Report per-method supported language assumptions. GLiNER model scores and rule scores need separate interpretation. A1 isolates the effect of cues, all else fixed.

### 12.3 Metrics — exact definitions

1. **Exact-span entity precision/recall/F1:** same `start`, `end`, `label`; one-to-one matching only. Count TP, FP, FN; report micro/macro/per-class/per-slice with denominators and zero-denominator convention.
2. **Relaxed-span match:** optional separate one-to-one matching with same label and intersection-over-union of character spans >=0.5. Never silently substitute relaxed match as exact.
3. **Entity leakage rate:** fraction of gold sensitive entity spans **not fully covered** by the automatic predicted redaction union, irrespective of predicted class. Report by class/slice. This differs from classification recall; a mislabeled but covered token can reduce raw-text leakage while being a type error.
4. **Prompt leakage rate:** fraction of PII-containing prompts with at least one gold span not fully covered by automatically proposed redactions. Denominator excludes prompts with no gold PII; report negative count separately.
5. **Over-redaction:** characters redacted outside gold entity coverage and/or prompts with any false redaction in the 20% PII-negative controls. Give both counts/rates; avoid using precision alone for broad spans.
6. **Manual review:** separate UX/functional tests. **Never** mix manually corrected spans into the automatic detector's benchmark results.
7. **Runtime:** model cold-load, median (p50), p95, mean per-prompt CPU inference and total pipeline; same prompts, batch=1, defined warmup/iterations, per machine. Record CPU model, Python/torch/GLiNER versions, RAM and package revision; no invented speed claims.
8. **Statistical uncertainty:** bootstrap 95% CIs by **template family** (clustered resampling), not naive record-level if multiple translations share a family. Pair baseline/hybrid comparisons on same family IDs. Report intervals and practical effect sizes, not unsupported significance claims.
9. **Reproducibility:** deterministic generator with documented environment and hash; exact package and model revision lock; repeat runs on both hardware platforms; note stochastic variations.

### 12.4 Evaluation safeguards

- Implement a tiny **hand-calculated gold fixture** with TP/FP/FN and coverage rates before running benchmark; test metric code against it.
- Fix scoring policies in `docs/EVALUATION_PLAN.md` *before* opening frozen test results.
- Do not choose a threshold based on test/challenge results. Tune only on dev. Record every change, config hash and run ID.
- If challenge results differ sharply from templated test, report the gap. Don't quietly omit the challenge because scores look bad.
- Use carefully labeled negatives and multi-entity cases to detect shallow pattern overfitting.
- Error taxonomy: Romanized name missed; Devanagari postposition boundary; confusable number; wrong class; over-redaction; overlap/adjacency; script-digit mismatch; chunk boundary; unsupported query type; model loading failure.
- A model may perform worse than rules. That's a legitimate negative result. Do not promise B4 always wins.
- Include software quality results separate from model research metrics.

### 12.5 Suggested outputs

`results/<run_id>/manifest.json`, `metrics_summary.csv`, `per_slice.csv`, `per_class.csv`, `leakage.csv`, `latency_machine_A.csv`, `latency_machine_B.csv`, `bootstrap_intervals.csv`, `error_taxonomy.csv`, plots (PNG/SVG), and `README_RUN.md` containing commands and honest environment limits. Sanitize/redact any representative error examples before sharing.

---

## 13. PUBLIC LITERATURE REVIEW AND PAPER STRATEGY

### 13.1 Reality check on novelty

The following are **existing 2026 publications, not hypothetical**:

- **REDACT** (EMNLP 2026 Industry): multilingual PII benchmark with code-switching and evaluation including Presidio and GLiNER. `https://aclanthology.org/2026.emnlp-industry.204/`.
- **PII-Bench** (ACL 2026): evaluates query-aware privacy protection and relevance of PII in prompts. `https://aclanthology.org/2026.acl-long.227/`.

**Therefore do NOT claim:** “first multilingual PII benchmark,” “first GLiNER PII comparison,” “first PII sanitizer for LLM prompts,” “novel because it mixes languages,” or “automatically protects all personal details.”

### 13.2 Defensible prospective contribution (to validate, not assert)

A constrained open-source, fully local **human-review pipeline** and **fine-grained synthetic analysis of Hindi/Latin-script code mixing and structured Indian-context PII**, with an explicitly reported hybrid reconciliation tradeoff and reproducible open tooling. The precise gap must survive literature review; otherwise the engineering project can be completed under the same title but the paper must use a narrower, honest empirical/tool evaluation claim.

### 13.3 Desk-review protocol

- Read **at least 15 relevant full papers** from 2022–2026 (include closest papers rather than only supportive ones). Each team member reads >=8, with overlap for the most relevant 3.
- Search ACM DL, IEEE Xplore metadata/open versions, ACL Anthology, arXiv, Google Scholar. Use accessible legal open copies; no pirated papers or paid accounts required. Track `title`, `year`, `DOI/URL`, `dataset`, `languages`, `model`, `benchmark`, `human review`, `evaluation`, `licensing`, `overlap`, `remaining specific question`.
- Main queries: `romanized Hindi PII detection`, `Hinglish personal entity recognition`, `code-mixed entity privacy`, `local prompt sanitization`, `Presidio GLiNER hybrid`, `Hindi named entity recognition privacy`, `synthetic PII benchmark leakage`, `human in the loop redaction`.
- Each row must be **personally checked**; no fabricated abstract/DOI or claims from search snippets alone.
- After matrix, write 1-page **gap statement** and ask the advisor to approve the contribution type **before** creating claims in an abstract.
- Literature review is **desk research**, allowed by the no-ground-research constraint.

### 13.4 Paper outline

1. Abstract (only measured findings).
2. Introduction and motivation, with scope disclaimer.
3. Related work with direct comparisons to REDACT/PII-Bench and code-mixed NER research.
4. Research questions and threat model.
5. Synthetic dataset design, annotation, template-family split, no-PII controls and potential realism bias.
6. Architecture and B0–B4/A1 method details.
7. Evaluation protocol, environment, metrics and clustered CIs.
8. Results by slice, class, leakage, false positives and runtime; include unexpected/negative results.
9. Error analysis and limitations (no field study, artificial text, privacy gap).
10. Ethical/privacy considerations, reproducibility and future work.
11. References and artifacts availability.

### 13.5 Venue constraint

Find exact faculty requirements: submission vs acceptance vs publication; Scopus specifically or not; proceedings/indexing and acceptable workshop/student venue; dates; page limit; APC/registration fee. **Nothing here promises acceptance or a free publication venue.** If no eligible free venue exists, escalate immediately; do not hide money requirements.

---

## 14. TEST PLAN AND QUALITY GATES

### 14.1 Mandatory unit tests

- EMAIL: simple, punctuation, `+` in local part, Unicode neighboring text, invalid format negatives.
- PHONE: `+91` with separators, Devanagari digit inputs, mixed Latin/Devanagari digits, boundary controls, invalid lengths, dates/amounts as negatives.
- ID_LIKE and POSTAL_CODE: cue proximity, absent cues, competing numeric classes, address span overlap.
- PERSON/ADDRESS: source-specific cue tests, Hindi postpositions, honorifics, mixed-script names, ambiguity fixtures.
- Reconciler: identical overlaps, partial overlaps, manual priority, duplicate source, nested email name, address/postal containment.
- Sanitizer: right-to-left, repeated identical entity, placeholder collision, empty selection, invalid offsets, multi-script input.
- Unicode: emoji/surrogate pairs, combining marks, Devanagari conjuncts, zero-width joiners, non-Latin digits, code point/UTF-16 conversion and grapheme-safe manual range.
- Chunking: split and overlapping entity, no substring mismatch, long prompt and model-error fallback.
- Evaluation: hand-worked TP/FP/FN, IoU, leakage coverage, negative controls, family leakage detection and CI seed stability.

### 14.2 API/integration tests

- `GET /health`, `model-status`, analyze three modes, sanitize reviewed spans, malformed JSON, huge input, error responses, no echo of prompt, repeat determinism for rules.
- Simulate missing model and verify visible degraded mode and `engine_used` accuracy.
- Test localhost bind by trying remote interface (should fail), offline browser with developer network inspector, no remote URL assets.
- Check DOM XSS injection inert, no accidental user content in URL, no localStorage/sessionStorage, no prompt in logs or crash report.

### 14.3 E2E acceptance

Automate Playwright if there is time; otherwise document and screen-record a human-run test checklist (team members using **fictional** inputs, not research participants). Tests: paste English/Hindi/Hinglish; analyze; deselect; add; sanitize; copy; clear; resizing; keyboard-only; model-unavailable banner; no network on runtime; correct output after editing prompt (stale-state reset).

### 14.4 CI gates (local scripts acceptable; hosted CI not required)

- Code formatting/lint and backend frontend type checks.
- Unit, API and Unicode tests.
- Dependency/model license check and no secret tokens; `.gitignore` for raw prompts, `data/private_generated`, model cache, test artifacts.
- No flaky demo mode: clean-run smoke commands documented.
- Every task reports one of **Designed / Implemented / Executed / Measured / Reviewed**. Mark **Measured** only after empirical run, **Reviewed** only after peer review.

---

## 15. SEVEN-DAY P0 FEASIBILITY GATE — START HERE

This gate can begin **now**, before full advisor paper approval. Actual day durations depend on team time; these are work packages, not a promise of seven calendar days.

| Day | Build/check | Evidence / acceptance |
|---|---|---|
| 1 | Both machine environments; audit old POC; rerun existing tests; establish repo, license audit, exact requirements | Each laptop launches rules-only POC and logs real versions/results; no hidden environment dependency |
| 2 | Test EMAIL + PHONE detection on 30 internal fictional prompts across S1/S2/S3/S4, including Indic digits | Target >=95% recall on this small smoke set, zero corrupted offsets; failure documented, not disguised |
| 3 | Improve entity types, reconciler, sanitizer and manual precedence; run Unicode suite | No span corruption, no placeholder collision, no unexpected raw-text logging |
| 4 | Create annotation guide, romanization policy and a 30–100-record annotated pilot | Gold spans validate; Hindi writing/reading competence and disagreement policy actually verified |
| 5 | Install exact Apache-2.0 GLiNER v2.1, benchmark CPU startup/inference on **both** laptops; Presidio baseline import attempt | Actual measured times/memory, model ID/revision and errors in POC report, no paid API |
| 6 | Complete end-to-end UI (existing POC or new vertical slice), enable hybrid if ready | Paste -> detect -> review -> sanitize -> copy; engine mode accurately shown |
| 7 | Offline smoke, adversarial cases, summarize feasibility, draft gap statement, advisor check | `docs/POC_REPORT.md` signed by both; academic registration risks listed |

### 15.1 G0 decision rules

**GO for engineering build** if rules + review + sanitize work locally, Unicode-span tests pass, clean bootstrap on both machines is reproducible, and GLiNER can be loaded locally or a specific OSS model alternative is approved and measured. **GO for irreversible academic registration** additionally requires an advisor-accepted contribution framing and a realistic paper deadline plan. If GLiNER fails: rules-only app may remain a prototype, but do not pretend the proposed **hybrid research** is implemented; report blocker and decide model fallback before registration.

**NO-GO / fix before committing:** inability to annotate Hindi meaningfully, no laptop can run the model even with measured optimizations, primary requirements demand unavoidable paid services, unworkable submission deadline, unresolved model license, or inability to identify a defensible paper contribution that the guide will accept.

### 15.2 Mandatory `docs/POC_REPORT.md` template

```text
Date, owner and commit SHA:
Machine A: OS, Python, RAM, CPU, free disk, model device, commands, result:
Machine B: OS, Python, RAM, CPU, free disk, model device, commands, result:
Rules smoke: N, by-class TP/FP/FN, cases failing:
Unicode/offset tests: run command, passed/failed:
GLiNER: exact model ID/revision, install result, cold load, p50/p95, memory, failure modes:
Presidio B1: install status and baseline language limitations:
End-to-end offline UI: evidence and known bugs:
Hindi annotation capability: who validated, sample size and disagreements:
Closest papers read and overlap:
Unresolved open-source license issues:
GO / CONDITIONAL GO / NO-GO and written reasons:
Advisor decision and date (if obtained):
```

---

## 16. FULL PROJECT ROADMAP — ~20 WEEKS + BUFFER

The semester deadline remains **unknown**; substitute actual dates before scheduling. Every phase ends with artifacts and test evidence, not just code commits. A paper starts in Week 1.

| Phase | Target weeks | Person A (backend/data/evaluation lead) | Person B (frontend/NER/paper lead) | Gate |
|---|---|---|---|---|
| P0 | Pre-reg / Week 1 | POC audit, bootstrap, rules tests | UI POC, CPU model timing, Hindi capability | G0 feasibility report |
| P1 | Weeks 1–2 | Annotation guide, romanization policy, taxonomy | Literature matrix + threat model + baseline paper outline | G1 15-paper plan, approved definitions |
| P2 | Weeks 3–4 | FastAPI schemas, rules/context/validation | React scaffold, UI state, model adapter skeleton | G2 API and rules integrated |
| P3 | Weeks 5–6 | Sanitizer, overlaps, Unicode and API tests | Review UI, grapheme spans, accessible copy flow | G3 working product review loop |
| P4 | Weeks 7–9 | Synthetic generator, 3,000 dataset, family split | Blind challenge set, Hindi audit, data card | G4 frozen split hash |
| P5 | Weeks 10–12 | Evaluation CLI, B0/B1/B2, metrics/CI | GLiNER B3/B4, chunking tests, integration | G5 all baselines run on dev |
| P6 | Weeks 13–15 | Frozen experiment B0–B4, A1, error analysis | Latency on two CPUs, figures, literature positioning | G6 test results frozen with manifests |
| P7 | Weeks 16–17 | Security/OSS audit, reproducible scripts | Accessibility, optional E2E, demo polishing | G7 clean-room rerun |
| P8 | Weeks 18–20 | Final artifacts, README, reproducibility | Manuscript, guide revisions, viva slides | G8 final handover |
| Buffer | Weeks 21–22 | Targeted fixes and re-runs | Advisor/paper formatting | Final faculty signoff |

**Roles are accountable, not isolated.** Each person must be able to explain the model/rules boundary, annotation/split methodology, offset bugs and evaluation math. Pair review the hardest features. Rebalance if one person has more free time; record any change.

### 16.1 Cut order if deadline slips (top is first to remove)

1. Fine-tuning and extra model checkpoints.
2. Additional transliteration experiment/augmentation beyond the fixed four slices.
3. Optional threshold calibration graphs, advanced attribution dashboards.
4. Optional Playwright automation (keep manual E2E + unit/API tests).
5. Nonessential benchmark visualization UI (keep CSV, plots and tables).
6. Complex UI themes/animations.

**Never cut:** honest results/paper, core four slices, rule detector, reviewable sanitization, CPU GLiNER+hybrid **if the registered paper requires that contribution**, frozen evaluation methodology, offset safety, reproducibility and basic license audit. If any never-cut item becomes impossible, escalate to advisor for scope amendment; do not quietly rename a missing component as implemented.

---

## 17. WORK PACKAGE BACKLOG WITH TESTABLE DEFINITIONS OF DONE

Codes indicate order and dependencies. An agent should implement each in a short tested slice.

| ID | Depends | Work package / main deliverable | Done when... |
|---|---|---|---|
| W00 | — | Import POC / baseline tag / documentation | Old 12 tests rerun and results recorded; existing functionality characterized |
| W01 | W00 | License/OS bootstraps/version locks | Clean install on both laptops; approved model+packages; no hidden paid software |
| W02 | W00 | FastAPI `GET health` and request validator | Target API responds locally; input limits and no-PII logs tested |
| W03 | W00 | Rules/Unicode/context + reconciliation | Deterministic cases, mixed Indic digits, overlap, collision pass |
| W04 | W01, W03 | GLiNER CPU adapter + chunking | Exact model loaded offline; actual spans mapped, CPU measured, error fallback |
| W05 | W03, W04 | Hybrid and sanitizer contracts | B2/B3/B4 independent outputs + manual-override sanitized result correct |
| W06 | W02, W05 | React review UI | All steps work without CDN/network, keyboard and offsets tests |
| W07 | W03 | Presidio B1 baseline | Reproducible baseline with documented supported languages |
| W08 | W06 | Privacy/offline and security audit | localhost network-only, XSS-safe DOM, no body logs, client storage check |
| W09 | W03 | Unit/API/Unicode/metric fixtures | All mandatory tests pass with reproducible command |
| W10 | W03 | Annotation guide + template generator | Schema validated, no scraped data, provenance recorded |
| W11 | W10 | Family split + challenge + freeze | 3,000 target, split manifest, hashes, leak-free family groups, challenge locked |
| W12 | W05, W07, W11 | Baseline evaluation + bootstrap | B0–B4/A1 runs on same frozen test, correct hand-worked metrics |
| W13 | W12 | Latency/error analysis on both machines | Actual CPU figures, CIs, plots and failure taxonomy with denominators |
| W14 | W10 | Literature matrix + paper | 15 papers read, advisor-approved narrowed claim, manuscript with measured evidence |
| W15 | W08, W12, W14 | Release + guide/viva deliverables | Clean setup/reproduction, OSS notices, no sensitive data release, demo complete |

**Progress protocol for each ticket:** `Purpose -> files touched -> implementation -> test commands -> actual output -> acceptance -> risks -> peer review`. Agent must not replace “actual output” with a prediction.

---

## 18. ENVIRONMENT SETUP AND RUN COMMANDS

### 18.1 Immediately available original POC

```powershell
# From extracted pii-sanitizer-poc directory (contains pii/ and tests/)
python -m unittest discover -s tests -v
python -m pii.server
# Open http://127.0.0.1:8765
```

### 18.2 Intended final environment (after scripts exist)

```powershell
# On both Windows laptops, first install approved open-source Python 3.11,
# Node.js LTS, Git, and Firefox/VSCodium if needed.
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
# Install project dependencies with the chosen generated lock/requirements file.
# Do not run made-up installation scripts before the agent creates them.

# After backend/app/main.py exists and requirements are installed:
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Separate terminal, after frontend is scaffolded:
cd frontend
npm ci
npm run dev
```

Linux equivalent uses `python3.11 -m venv .venv`, `source .venv/bin/activate`, same `python -m uvicorn` and npm commands. If the chosen Python import path is adjusted, update these commands and README together.

**Model provisioning:** use exact approved local GLiNER model ID/revision. One-time Hugging Face file download is permissible **for software installation**; no prompts or user data should be transmitted. In production/runtime, load the pinned *local snapshot path* rather than relying on live resolution of the model ID; set `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` (and any applicable loader-specific offline setting), then verify model loads with networking disabled. Do not claim initial download works without internet.

**Dependency locks:** use an approved lock mechanism, commit lockfiles, pin Python and Node major versions, record `pip list --format=freeze`/`npm ls` per machine and model SHA, avoid mixing ad-hoc pip commands between machines. Ensure no unapproved unlicensed transitive/model dependency enters the release.

### 18.3 Future reproducibility commands (create scripts before advertising them)

```powershell
.\scripts\bootstrap.ps1
.\scripts\run_tests.ps1
python research/generate_dataset.py --config research/configs/dataset.yaml
python research/make_splits.py --seed 2026
python research/run_benchmarks.py --config research/configs/experiments.yaml
python research/evaluate.py --results results/<run-id>
.\scripts\reproduce_paper.ps1
```

The command names above are the **planned CLI contract**. They are not currently implemented by the v0.1 POC. When implementing, use argparse, stable output directory conventions and fail-fast validation. Replace placeholder `<run-id>` with the actual folder before executing.

---

## 19. KEY RISKS, STOP CONDITIONS AND FALLBACKS

| Risk | Detection signal | Mitigation | Honest fallback |
|---|---|---|---|
| GLiNER too slow on CPU | Actual high p95/load memory on both laptops | Shorter windows, lazy load, batch=1 profiling | Visible rules-only UX; hybrid research stays blocked until approved alternate works |
| Hindi annotations unreliable | Team cannot read/agree on Hindi samples | Small double-checked pilot, clear policy | Restrict Hindi claims; obtain advisor scope approval before registration |
| Synth data too easy/circular | Challenge recall collapses | Blind authored structures, hard negatives, family split | Publish failure study and limitation, not inflated “high accuracy” |
| Baseline Presidio unavailable | Dependency conflict/Windows install | Isolated environment, version pin | Document blocker; advisor-approved OSS comparator |
| PII accidentally persists | Text found in logs/localStorage/results | Security tests, redaction, gitignore, review | Stop release; delete sensitive artifacts and rerun audit |
| Frozen tests contaminated | Same family in dev/test | Split script assertion and hash | Regenerate split once with documented new protocol before reporting |
| Paper novelty overlap | REDACT/PII-Bench cover claim | 15-paper matrix, narrower research question | Tool/empirical negative-result paper if guide accepts; don't claim novelty |
| Faculty requires paid indexed venue | Official fee/venue documentation | Verify early, discuss alternative approved venue | Escalate; cannot guarantee cost-free publication |
| Project too big for 2 students | Missed gate with paper late | Explicit cut order, early outline | Preserve core+paper, remove stretch work |
| False sense of privacy | Reviewers/users infer leak-proof protection | UI warnings, manual review, failure analysis | Market as research prototype, not certified privacy service |

### 19.1 Three levels of completion

- **Level A (technical survival):** rules + human review + sanitizer + local UI + tests + synthetic generator + small baseline comparison. Useful fallback **but insufficient to claim B4 hybrid research**.
- **Level B (required registered target):** A + GLiNER CPU + B0–B4 + A1, frozen S1–S4 benchmark + challenge + paper. This is the **actual final-year project goal**.
- **Level C (stretch):** extra model fine-tuning/quantization, additional language perturbation, extra ablations, publication-grade tooling polish.

If any critical tool component fails, do not silently treat a lower level as meeting a higher level. The goal is **Level B**.

---

## 20. PAPER AND VIVA DELIVERABLES

### 20.1 Mandatory submissions

- Working source repository with public-safe sample input, locked env and exact model provenance.
- Full final plan, decision log, risk log and progress statuses.
- `ANNOTATION_GUIDE.md`, `ROMANIZATION_POLICY.md`, `DATA_CARD.md`, `EVALUATION_PLAN.md`, family-split manifest and experiment config.
- Baseline/hybrid run outputs and CIs, error taxonomy, latency measured on both laptops.
- Manuscript/report, references, factual submission metadata and faculty signoff.
- `LICENSE_AUDIT.md`, third-party notices, security limitations and clean-room reproducibility instructions.
- Demo recording and viva script with **synthetic** examples only.

### 20.2 Seven-minute viva demonstration

1. 0:00–0:45: Problem, scope, exact limitations (not 100% private).
2. 0:45–1:45: English/Hindi/Hinglish/mixed examples and review-highlight workflow.
3. 1:45–2:45: Accept/reject/add spans, undo, sanitize and copy locally.
4. 2:45–3:30: Show model status and intentionally missed example corrected manually.
5. 3:30–4:30: Architecture, Unicode-safe span handling and no-cloud/network proof.
6. 4:30–5:45: B0–B4 and A1 per-slice results, negative controls, latency on two CPUs.
7. 5:45–7:00: Closest research overlap, measured contribution, failures and future work.

**Never demo with actual contacts, employee records, university student lists or real identification documents.**

### 20.3 Likely viva questions (prepare exact evidence)

- Why is this different from Presidio or GLiNER alone?
- Why is synthetic data valid for *your stated* research questions, and where does it fail?
- Why can aggregate micro-F1 hide Hinglish PERSON misses?
- How do you know your train/dev/test family split is uncontaminated?
- Why is 525 per slice an *approximate* goal if families are grouped?
- How do you convert code-point offsets to UTF-16, and why does that matter?
- What happens with non-Latin digits, emojis and conjunct characters?
- Why compare latency on CPUs and not only RTX GPUs?
- What does “local-first” actually protect, and what does it not?
- What did REDACT/PII-Bench already do? What is different in your measured experiments?
- Why can high recall alone be unsafe if false positive redactions become severe?

---

## 21. FINAL ACCEPTANCE CHECKLIST

### A. Software

- [ ] Cold install and launch on both machines with pinned open-source stack.
- [ ] Entire required flow works on Firefox/Chromium locally with network blocked after installation.
- [ ] Rules, GLiNER and hybrid can each be selected/benchmarked and are labeled truthfully.
- [ ] Original text stays local; sanitization requires review action.
- [ ] All six labels implemented as defined, with realistic limitations reported.
- [ ] Unicode span mapping, grapheme selection, overlaps and placeholder collisions tested.
- [ ] Errors do not leak raw prompt; no analytics/CDNs/localStorage/request-body logging.

### B. Research

- [ ] Annotation guide and Romanization policy signed before dataset generation.
- [ ] 3,000-target synthetic prompts across S1–S4, accurate family-disjoint dev/test counts.
- [ ] Independent 300-record challenge set with provenance and no tuning.
- [ ] B0/B1/B2/B3/B4/A1 completed or documented advisor-approved deviation.
- [ ] Exact-span, leakage, over-redaction, slice/class counts, cluster-bootstrap CIs, latency measured.
- [ ] Frozen manifest, experiment configs, model revision, code commit and reproducible scripts.
- [ ] >=15 directly read papers, real overlap table and narrow claims.

### C. Academic and release

- [ ] Advisor approves contribution framing, venue expectation and deadline.
- [ ] Paper/report complete with limitations and no invented results.
- [ ] Third-party licenses checked; no raw private contact data publicly released.
- [ ] Both members reproduce and explain the architecture and results.
- [ ] Faculty demo and viva defense rehearsed on synthetic examples.

**No other feature is allowed to displace these completion items.**

---

## 22. FIRST 10 ACTIONS — EXECUTE IN ORDER, START NOW

1. **Create a repository from v0.1 POC** (or inspect the existing one), save the old commit/tag, and run its 12 Python tests yourself on both laptops. Save raw command outcomes **without PII text**. Replace the legacy Kannada-specific test with a language-neutral Unicode-digit test, and remove hard-coded plausible telephone numbers from any public fixture before publishing the repository.
2. **Copy this document** to `docs/FINAL_MASTER_PLAN.md` and create short root `AGENTS.md` referencing it.
3. Create `docs/DECISIONS.md` using fixed decisions in Section 0; conduct the compact agent interview for the missing deadline/Hindi/paper/OS constraints. Do not re-litigate Kannada.
4. Audit actual licenses for GLiNER package/checkpoint, Presidio, React/FastAPI and their relevant dependencies. Record approved versions and install on CPU.
5. Build the **G0 Hindi/Hinglish 30–100 prompt fixture and annotation rubric** with a fluent reader inside the two-person team, or identify the academic scope blocker immediately.
6. Integrate the **GLiNER CPU adapter** into a minimal local Python script and time it on both machines. Do not start full React redesign before proving the NER core can load.
7. Stabilize Unicode offset tests and manual-overrides behavior in rules/reconciler; fix broken cases with clear regression tests.
8. Implement the target FastAPI analysis/sanitize contracts and progressively migrate/replace the UI with React review flow.
9. Draft literature matrix including REDACT and PII-Bench, then ask advisor whether the narrowed empirical contribution is acceptable.
10. Produce `docs/POC_REPORT.md` with real measured tests and a GO/NO-GO decision **before irreversible academic registration**. If the topic is already registered, use this as the first project checkpoint and escalate identified blockers instead of silently changing the title.

**One-step command to tell your agent:**

```text
Read docs/FINAL_MASTER_PLAN.md. Start with Section 0 interview and Section 22 action 1.
Audit the existing POC. Execute and record real tests. Build no paid or proprietary
software dependencies, use no ground research or user data, and implement only the
next accepted slice. Report blockers plainly. The required goal is Level B, not rules-only.
```

---

## 23. CHANGE LOG AND DECISION RECONCILIATION

| Disputed earlier point | Final ruling and reason |
|---|---|
| v1.0 contained Kannada | Removed entirely at owner's explicit request |
| v1.1 made Kannada exploratory | Removed entirely; do not maintain Kannada-specific requirements |
| v1.0 suggested many experiment axes and 8 interview rounds | Narrow to fixed B0–B4+A1, targeted interview, still complete agent coverage |
| v1.1 3,000 data arithmetic | Corrected to ~525 test prompts *per core slice* when 70% test |
| v1.1 proposed Presidio baseline only | Accepted: own rule/sanitizer and hybrid core, Presidio comparator |
| v1.1 CPU-only baseline | Accepted on both laptops, GPU optional |
| v1.1 planned no cloud LLM utility evaluation | Accepted; utility testing not a core RQ |
| v1.1 required human review | Accepted; cannot claim detection never fails |
| v1.1 required 300 blind challenge prompts | Accepted; separate, no tuning |
| Earlier POC already tested | Preserve evidence; do not claim GLiNER/benchmark is already built |
| Novelty claim | Prohibited until comparing REDACT/PII-Bench and 15 papers; do not promise acceptance |
| All tools open-source | Required stack open source; existing Windows host and optional proprietary coding assistants are not required software |
| No field research/surveys | Synthetic and published desk research only; internal QA by team, no recruited participants |

### Current truth at publication of this plan

- **Verified from public documentation:** Apache-2.0 GLiNER multi-v2.1 model, MIT Presidio, existence of REDACT and PII-Bench, and public GLiNER inference API.
- **Previously executed only in sandbox:** core rules-only POC tests and endpoint smoke tests, as recorded in prior work; not replicated on student devices.
- **Not yet done:** download and measure GLiNER on both student machines, build full hybrid/React/FastAPI/evaluation, freeze/annotate 3,000 + 300 dataset, publish paper, confirm advisor decisions.
- **Owner-specified fixed constraints:** no Kannada, all required project components open-source/free, no surveys or field research. All future agents must preserve these.

> **Final instruction:** Build this as a defensible *research prototype with measurable limitations*, not a marketing claim of perfect PII protection. Begin the first executable slice now; make every next claim earn its evidence.
