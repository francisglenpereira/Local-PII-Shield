# AGENTS.md — Local PII Shield

## First instruction
Read `docs/FINAL_MASTER_PLAN.md` entirely, especially Sections 0, 5, 15, 17 and 22.
Treat it as the one authoritative plan. This repo contains a rules-only POC;
GLiNER / Presidio / hybrid / full evaluation are NOT implemented yet.

## Workflow
- Interview the owner about outstanding high-impact decisions using AskUserQuestionTool
  if available, otherwise conversational questions. Do not re-ask settled decisions.
- The owner authorizes starting P0 now. Run actual tests and log real evidence.
- Work in tested vertical slices. Update `docs/STATUS.md` and `docs/DECISIONS.md`.
- After each change report files changed, tests actually run, findings, blockers.
- Only status labels: Designed / Implemented / Executed / Measured / Reviewed.
- Do not claim novelty, reliable privacy, publication acceptance, or model performance.

## Nonnegotiable
- English, Hindi, Hinglish, mixed Hindi/English only. No Kannada.
- All REQUIRED project tools and model weights must be open-source/open licensed;
  no proprietary APIs or paid features, no cloud inference, no telemetry.
- Only synthetic research data. No fieldwork, surveys, real prompts or external annotators.
- CPU baseline on both laptops. Local HTTP bind 127.0.0.1, offline runtime after install.
- Preserve original text Unicode code-point offsets; test JS UTF-16 mapping.
- No PII prompt logging, persistence, or echo in errors; no CDN or browser tracking.
- Presidio is a baseline, not the required core sanitizer.
- GLiNER model ID must be urchade/gliner_multi-v2.1 (Apache-2.0); never the older CC-BY-NC gliner_multi.
- Paper/real study claims require 15-paper review, frozen synthetic test and blind challenge.
- Do not redesign the prototype before reproducing its original tests.
