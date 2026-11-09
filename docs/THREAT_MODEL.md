# Threat model — Local PII Shield (research prototype)

**Asset:** the user's original prompt text (may contain PII) while it is inside the local tool. **Deployment:** single user, one machine, server bound to `127.0.0.1:8765`, browser on the same machine. **Not a certified privacy product.**

| # | Threat / mistake | Implemented mitigation (evidence) | Residual risk |
|---|---|---|---|
| T1 | Prompt sent to the network | Loopback bind (LAN connect timed out, audit 2026-11-09); no CDN/remote URLs in UI (`tests/test_web_static.py`); model loaded offline with `HF_HUB_OFFLINE`/`TRANSFORMERS_OFFLINE`, telemetry disabled; W04 benchmark ran with Python sockets blocked | OS, browser extensions and clipboard managers are outside the tool's control |
| T2 | Prompt persisted or logged | Request logging disabled; no storage/cookies (`test_web_static`, browser check: localStorage/sessionStorage empty); errors are generic and never echo input (`tests/test_server.py`); model errors reported as exception class only | OS crash dumps / swap |
| T3 | DNS rebinding / cross-site request from a malicious web page | Host allow-list, same-origin `Origin`/`Sec-Fetch-Site`, JSON-only content type, no CORS headers (M5 tests) | Local malware with direct socket access |
| T4 | Script injection via prompt text | All user text rendered with `textContent`/text nodes; CSP `script-src 'self'`, `frame-ancestors 'none'` (browser check: `<img onerror>` inert) | Browser vulnerabilities |
| T5 | Resource exhaustion | 60 KB body cap, 10,000 code-point text cap, 1,000-entity cap, 5 s socket timeout, bounded chunked inference, inference lock (M5, milestone B tests) | One local user can still load the CPU |
| T6 | False negative (missed PII) | Human review is mandatory before sanitizing; manual add/relabel; hybrid B4; leakage measured in `paper/tables/` | **Users can still miss entities; measured leakage is non-zero** |
| T7 | False positive / over-redaction | Untick, relabel, remove; sanitized preview before copy; false-redaction rate reported | User may accept unnecessary redaction |
| T8 | Manual correction silently overridden | Reviewed spans unioned with manual precedence (`resolve_reviewed`, M3 tests incl. a fixed partial-overlap leak) | Overlapping selections are merged, which may redact slightly more than intended |
| T9 | Stale output copied after edits | Selection key check before copy; output invalidated on any change (M4) | Clipboard history retains copied text |
| T10 | Placeholder collision | Collision scan with renumbering (`test_placeholder_collision`) | An AI model may still interpret placeholders unpredictably |
| T11 | Model supply chain | Exact revision, safetensors only (no pickle), SHA-256 verified before load, license audit (`docs/LICENSE_AUDIT.md`) | Trust in PyPI wheels; C1/D21 Intel runtimes in Windows torch |
| T12 | Test contamination | Family-disjoint split, frozen SHA-256 manifest, runner refuses mismatched files, evaluation plan fixed before test | Templates authored by one party (D11) |
| T13 | Unsafe publication of generated numbers | Record files git-ignored; only counts/hashes committed | Re-generation from the public generator reproduces the same format-valid numbers |
| T14 | Optional phone companion mode widens access beyond the laptop | Off by default; server still binds to `127.0.0.1`; exactly one validated `*.ts.net` name (`--trusted-host`) added to Host allow-list and as an `https://` same-origin Origin; forwarded headers ignored; no CORS; Tailscale **Serve** (tailnet-only HTTPS), never Funnel (`tests/test_companion.py`, `docs/PHONE_COMPANION.md`) | Any device signed in to the tailnet can use the app; prompt text leaves the laptop's memory boundary (encrypted in transit by Tailscale); phone browser/OS and Tailscale itself are trusted |

**Explicitly out of scope:** protecting data after the user pastes it into an external AI service; rehydration of placeholders; identity verification of ID numbers.
