# Viva script (7 minutes, fictional data only — plan §20.2)

1. **0:00–0:45 Problem & limits.** People paste personal data into AI prompts. Tool runs locally, proposes spans, user reviews, then sanitizes. Not a guarantee: the hybrid still leaks 34% of gold entities on our synthetic test set.
2. **0:45–1:45 Demo, four slices.** Start `python -m pii.server`; show model status “ready (offline, CPU)”. Paste: S1 `My name is Ravi Kumar, email ravi@example.invalid.` · S3 `Mera naam Sita Rao hai.` · S2 `मेरा नाम सीता राव है।` · S4 `Please call रवि कुमार on ९०००००००००.` Show highlights and sources (rules / model / hybrid).
3. **1:45–2:45 Review.** Untick a false positive; Copy becomes disabled until re-sanitize. Add a missed Devanagari name manually; relabel a span; sanitize; copy.
4. **2:45–3:30 Honest failure.** Show the missed Devanagari name and the fragmented address; correct manually. Switch engine to “Rules only” to show degraded mode works without the model.
5. **3:30–4:30 Architecture & safety.** Code-point offsets vs UTF-16; overlapping chunk windows; hybrid precedence; loopback + Host/Origin checks; no storage/CDN; network-blocked benchmark.
6. **4:30–5:45 Results.** `paper/tables/exp-v1_test.md`: B4 vs B2 leakage −11.6 to −28.6 pts (CI), false-redaction 31% vs 0%; S2/S4 weak; latency ~175 ms vs 0.1 ms. One laptop only (no second CPU).
7. **5:45–7:00 Related work & future.** REDACT already covers multilingual + code-switching with Presidio/GLiNER; our narrower contribution is local review + Hindi/Hinglish/mixed-script hybrid leakage analysis. Future: Presidio B1, human-verified Hindi, better address handling, dev-tuned thresholds.

**Prepared answers:** why synthetic data (no real PII allowed; limits stated) · why micro-F1 hides Devanagari failures (see slice table) · family split prevents template leakage (manifest + validator) · 510 vs 525 per slice (whole families kept together) · CPU latency because GPU is optional and not assumed.
