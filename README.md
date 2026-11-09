# Local PII Shield — local-first PII review & sanitization (research prototype)

Detects candidate personal data in English, Hindi (Devanagari), Hinglish and mixed-script AI prompts **on your own machine**, lets you review/correct every span, and produces a sanitized prompt. Rules + an offline GLiNER model (hybrid). **Not a privacy guarantee** — always review the output.

Authoritative plan: `docs/FINAL_MASTER_PLAN.md`. Current evidence: `docs/STATUS.md`. Decisions: `docs/DECISIONS.md`.

## 1. Setup (Windows PowerShell; Linux: same commands with `python3.12` / `.venv/bin/python`)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir --only-binary=:all: -r requirements-w04.txt   # CPU-only; see docs/LICENSE_AUDIT.md
.\.venv\Scripts\python.exe research\gliner_cpu_feasibility.py download   # one-time ~1.2 GB, pinned revision, SHA-256 checked
```

The app also works **without** the model download (rules-only, with a visible warning).

## 2. Run the app

```powershell
.\.venv\Scripts\python.exe -m pii.server            # http://127.0.0.1:8765 ; model loads in the background
.\.venv\Scripts\python.exe -m pii.server --rules-only
```

Optional phone companion mode (phone browser → laptop over a private Tailscale network; inference stays on the laptop): see [docs/PHONE_COMPANION.md](docs/PHONE_COMPANION.md).

## 3. Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
node --test "tests/js/*.test.js"
$env:PII_RUN_MODEL_TESTS='1'; .\.venv\Scripts\python.exe -m unittest tests.test_gliner_adapter   # needs the model
```

## 4. Reproduce the research results (exp-v1)

```powershell
.\.venv\Scripts\python.exe research\gliner_cpu_feasibility.py bench              # offline CPU latency/memory probe
.\.venv\Scripts\python.exe research\generate_dataset.py                          # must reproduce the SHA-256 in data/manifests/dataset_v1.json
.\.venv\Scripts\python.exe research\run_benchmarks.py --split dev
.\.venv\Scripts\python.exe research\run_benchmarks.py --split test
.\.venv\Scripts\python.exe research\run_benchmarks.py --split challenge
```

Aggregate tables: `paper/tables/`. Raw predictions and generated records stay in git-ignored `results/` and `data/private_generated/` (generated phone numbers are format-valid; never publish them).

## Limits
Synthetic template data only; Devanagari labels are not human-verified; Presidio (B1) comparator not yet run; one Windows laptop; see `docs/THREAT_MODEL.md` and `docs/DATA_CARD.md`.
