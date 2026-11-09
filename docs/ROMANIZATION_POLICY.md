# Romanization policy (W10) — v1.0

- **Status:** Designed (2026-11-09). Frozen together with `ANNOTATION_GUIDE.md` v1.0 before data generation.
- **Purpose:** make Hinglish (S3) and mixed-script (S4) text **controlled and reproducible**. Spelling variants are a *declared perturbation*, never invented ad hoc (plan §11.3).
- **Independence:** this policy governs the *dataset generator*. The rules engine's cue/stop-word lists (`pii/core.py`) are versioned separately and must not be edited to match test-set spellings after the test split is frozen (plan §8.3).

## 1. Romanization style

- Informal chat romanization as typed on English keyboards: ASCII letters only, no diacritics, no ITRANS/IAST capitals.
- Long vowels may be doubled (`naam`, `meraa`) or not (`nam`, `mera`) only via the variant table below.
- Proper names are capitalized in the canonical form; lowercase name variants are a separate declared perturbation (`lowercase_name`).

## 2. Variant lexicon (closed list)

`V0` = canonical; other variants are used only when the record's `difficulty` lists `spelling_variant`.

| Concept | Devanagari | V0 | Allowed variants |
|---|---|---|---|
| my (m.) | मेरा | mera | meraa |
| my (f.) | मेरी | meri | |
| name | नाम | naam | nam |
| is | है | hai | h, he |
| and | और | aur | or |
| to/for (postposition) | को | ko | |
| of | का / की / के | ka / ki / ke | |
| from | से | se | |
| please | कृपया | please | plz |
| phone/number | फोन / नंबर | phone / number | fone, no. |
| address | पता | pata | |
| identity | पहचान | pehchaan | pehchan |
| PIN code | पिन / पिनकोड | pin / pincode | |
| email | ईमेल | email | mail |
| send | भेजो / भेजिए | bhejo / bhejiye | |

Adding a word or variant requires a version bump (v1.1) recorded in `docs/DECISIONS.md` **before** generation; never after test results are seen.

## 3. Script and digit rules

- S3: all words Latin script. S4: Devanagari Hindi words with English words/phrases in Latin script in the same prompt; code-mixing position (start/middle/end) is a recorded perturbation.
- Digits: Latin (`0-9`) or Devanagari (`०-९`) digits are a separate perturbation dimension (`devanagari_digits`, `mixed_digits`) independent of word script. No other digit scripts.
- No zero-width characters except as the declared perturbation `zw_joiner` inside Devanagari words.

## 4. Fictional name list (paired scripts)

Names are drawn only from a fixed fictional list with a canonical Devanagari ↔ Latin pairing, e.g. `Sita Rao ↔ सीता राव`, `Ravi Kumar ↔ रवि कुमार`, `Asha Demo ↔ आशा डेमो`. The full list lives with the generator templates (W10/W11) and is versioned with this policy. The same family keeps the same name across its language renderings.

## 5. Limitations

The owner reads Hinglish but not Devanagari (D12); Devanagari spellings come from the closed tables above and are not independently human-verified. The variant set reflects common chat spellings chosen by the team, not a measured population distribution.
