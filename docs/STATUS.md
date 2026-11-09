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
  2. Kannada digits `೫೬` in `tests/test_core.py` despite no-Kannada rule. → fixed in M1 below.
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
