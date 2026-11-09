# Product readiness — Local PII Shield (2026-11-09)

**Verdict: CONDITIONALLY READY** — the local product works end to end and passes its acceptance tests on this laptop; conditions are listed in §6. It is a research prototype, **not** a privacy guarantee.

## 1. Launch (Windows PowerShell, from the project folder)

```powershell
# one-time setup
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir --only-binary=:all: -r requirements-w04.txt
.\.venv\Scripts\python.exe research\gliner_cpu_feasibility.py download      # ~1.2 GB, pinned + SHA-256 checked

# every time
.\scripts\start_app.ps1               # then open http://127.0.0.1:8765  (model loads in ~17-20 s in the background)
.\scripts\start_app.ps1 -RulesOnly    # no model
.\scripts\run_tests.ps1               # all automated tests  (-WithModel adds the real-model test)
```
Without the model download the app still runs (rules-only, with a warning). If PowerShell blocks scripts: `powershell -ExecutionPolicy Bypass -File .\scripts\start_app.ps1`.

## 2. Completed functionality
- Local server on `127.0.0.1:8765`; no cloud inference, no telemetry, no CDN, no storage; offline model load.
- Engines: **Auto** (hybrid when the model is ready, else rules with warning), **Rules only**, **Hybrid**, **Local model only**; truthful “Engine used”; live model status.
- Languages: English, Devanagari Hindi, Hinglish, mixed script; Unicode code-point offsets; Devanagari digits; emoji-safe.
- Review: highlighted prompt copy, per-span accept/reject, relabel, **Set to selection** (edit range), remove, add missed span (grapheme-safe); overlapping selections merged with manual precedence.
- Sanitize: placeholders `[PII_LABEL_n]`, collision-safe, right-to-left; non-PII text unchanged. Copy only for the current selection; clipboard fallback selects the output.
- Safety: Host/Origin/content-type checks, body/size/time limits, generic errors without input echo; About & privacy notice; long prompts up to 10,000 code points (chunked model windows).

## 3. Acceptance evidence (details and commands in `docs/STATUS.md`)
| Check | Result |
|---|---|
| Automated tests | `scripts\run_tests.ps1` → Python **110 OK** (1 model test skipped by default; passes with `-WithModel`), Node **10/10** |
| Clean room | fresh `git clone` + fresh package-free `.venv`: all tests pass; dataset regenerates the frozen SHA-256 hashes; server starts in rules-only mode (`/health` model_ready false, explicit hybrid → 503); with model files copied into the clone: model `ready`, hybrid analysis OK |
| Four-slice E2E (browser, real model) | S1/S2/S3/S4 fictional prompts → expected names, emails, phones (incl. `+91` and Devanagari digits), PIN, ID detected; manual add/merge; sanitized output keeps all non-PII text |
| Long prompt | 8,258 code points: hybrid 5.8 s, 4/4 entities found across windows, none left in output |
| Keyboard only | logical Tab order, visible focus ring, Enter/Space operate detect, toggle, sanitize, copy |
| Mobile width | 375×812 emulation: no horizontal scroll, no element outside its panel |
| Degraded mode | rules-only with explicit warning when the model is missing; 503 for explicit model modes |
| Privacy | no input echo in errors; `<img onerror>` input inert; no local/session storage or cookies |

## 4. Demo examples (fictional)
- `My name is Ravi Kumar. Email ravi@example.invalid, phone +91 90000 00000.`
- `मेरा नाम सीता राव है। मेरा ईमेल demo@example.invalid है, पिन ५६०००१।`
- `Mera naam Sita Rao hai, aadhaar 0123 4567 8901 hai.`
- `Please call रवि कुमार on ९००००००००० and email asha@example.invalid.`
- Show a miss: `मेरी दोस्त आशा डेमो कल आएगी` (no cue — likely missed) → add it with **Add selected span**.

## 5. Troubleshooting
| Symptom | Fix |
|---|---|
| “Local model … not installed — rules-only mode” | run the download command in §1; check `models\gliner_multi-v2.1\model.safetensors` exists |
| Model status stays “loading” | first load takes ~20 s; low free RAM slows it (peak ~3.5 GB) — close other apps |
| Port 8765 in use | stop the other instance (`Get-NetTCPConnection -LocalPort 8765`) |
| “Clipboard blocked” | output is auto-selected: press Ctrl+C |
| `403 forbidden` | open exactly `http://127.0.0.1:8765` or `http://localhost:8765` (other host names are rejected by design) |
| Script execution disabled | `powershell -ExecutionPolicy Bypass -File .\scripts\start_app.ps1` |

## 6. Known limitations (measured, exp-v1 synthetic test set)
- Hybrid still misses **34% of gold entities** (95% CI 24–44%); Devanagari slices ~52–56% leakage; **addresses are not reliably detected** (model returns fragments); PERSON without a cue in Devanagari is often missed. Human review is required.
- Hybrid falsely flags something in **31% of PII-free prompts** (mostly place names as ADDRESS).
- Model adds ~175 ms per short prompt and ~20 s startup; ~3.5 GB peak memory.
- Results are on synthetic templates only; Devanagari labels not human-verified (D12).
- Direct clipboard write not verified in the embedded test browser (fallback verified); no physical phone test; no screen-reader test; no automated browser E2E (Playwright not installed).
- Stdlib HTTP server, single user, not hardened for network exposure.

## 7. Remaining blockers / open decisions
D21 (Intel MKL/OpenMP in Windows PyTorch wheel — license decision), project LICENSE choice, D10/D11/D12 and D13–D15 advisor/academic decisions, 13 more literature rows, branches not merged (`feat/w01-w10-w04` → `feat/w05-hybrid` → `feat/product-completion`).

## 8. Product acceptance checklist
- [x] Starts locally with documented commands · [x] no cloud inference · [x] four language slices accepted · [x] rules / model / hybrid modes · [x] accurate highlights (code-point offsets verified) · [x] manual review & correction · [x] sanitized text without corrupting other content · [x] copy only for current selection + fallback · [x] clear model-unavailable handling · [x] keyboard and mobile-width checks · [x] automated + E2E acceptance tests · [ ] physical-device and screen-reader checks (optional) · [ ] owner/advisor sign-off
