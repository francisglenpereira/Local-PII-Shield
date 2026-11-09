# Local PII Shield — Starter project, **not the completed final system**

**START HERE:** `docs/FINAL_MASTER_PLAN.md`. This standalone document governs all implementation and research decisions.

This bundle includes the original small rules-only Python HTTP POC (with public demo
text and tests cleaned of hard-coded plausible phone numbers and Kannada-specific
content), a 12-test local suite, an AGENTS.md handoff, initial decisions and status.

## Run the existing rules-only POC now

```powershell
python -m unittest discover -s tests -v
python -m pii.server
```

Open `http://127.0.0.1:8765` in Firefox or Chromium. The backend binds to `127.0.0.1`.
Python 3.11 is the agreed target for the **future** stack; this legacy POC uses only
standard Python libraries. No model weights are included and no model inference happens.

## Critical missing components

- GLiNER multilingual v2.1 download/inference/offset mapping and hybrid reconciler
- Presidio comparator, FastAPI v1 API, React review UI
- 3,000-record synthetic dataset, 300 blind challenge, split manifests, benchmark and paper
- Machine-specific CPU measurements and advisor/venue approvals

## First actions

1. Run the existing tests on BOTH laptops, record exact results in `docs/STATUS.md`.
2. Read and follow Sections 0, 15, 17 and 22 of the final plan.
3. Confirm only unresolved decisions. No surveys, paid components or real user PII.

This is a student research prototype, not guaranteed PII protection.
