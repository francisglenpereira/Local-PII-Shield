# Annotation guide (W10) — v1.0

- **Status:** Designed (2026-11-09). Must be frozen before any dataset generation (plan §11.5, §21.B). Changes after the test split is frozen require a new guide version and a new experiment ID.
- **Scope:** synthetic, fictional prompts only (D03). No real people, contacts, IDs or scraped text.
- **Companion:** `docs/ROMANIZATION_POLICY.md` (Hinglish spellings, script/slice rules).

## 1. Language slices (exactly four; no other languages)

| Slice | Definition (decided mechanically from the text) |
|---|---|
| S1 English | Latin script only; no Hindi words except proper names. |
| S2 Hindi | Devanagari for all words; Latin allowed **only** inside EMAIL/ID values. |
| S3 Hinglish | Latin script only; contains ≥1 Romanized Hindi word from the policy lexicon. |
| S4 Mixed script | Contains Devanagari words **and** Latin English words outside entity values. |

A record whose text does not satisfy its slice rule is rejected by the validator.

## 2. Offsets (blocking rules)

1. Offsets are **Python Unicode code-point** indexes into the **raw generated text**, 0-based, half-open `[start, end)`.
2. `text[start:end]` must equal the intended entity surface exactly.
3. Never normalize (NFC/NFKC), lowercase, transliterate or strip the stored text. Devanagari combining marks, virama, nukta, ZWJ (U+200D) and ZWNJ (U+200C) inside a word belong to the word.
4. Spans never start or end with whitespace or punctuation, and never split a grapheme cluster.
5. Gold spans within one record are **non-overlapping** (no nested gold in v1.0) and sorted by `start`.
6. Offsets are set by the generator **at insertion time**; never recovered later with `.find()`.

## 3. Labels (exactly six; plan §8.1)

| Label | Include | Exclude |
|---|---|---|
| `PERSON` | Given/family names of an individual, multiword names as one span (`Sita Rao`). | Honorifics (`Mr.`, `Dr.`, `Shri`, `श्री`, `श्रीमती`), suffix `-ji`/`जी`, postpositions/copulas (`ko`, `ne`, `ka`, `ki`, `ke`, `se`, `hai`, `को`, `ने`, `का`, `की`, `के`, `से`, `है`), possessive `'s`, punctuation incl. `।`. Names inside an email are **not** labeled. Organisation/product names. |
| `EMAIL` | Full address `local@domain.tld`. | Trailing punctuation, surrounding brackets/quotes, `mailto:`. |
| `PHONE` | Contact number incl. `+91`/`0` prefix and internal spaces/hyphens; Latin or Devanagari digits as written. | Cue words (`phone`, `फोन`, `number`), trailing separators/punctuation. |
| `ADDRESS` | One contiguous personal address expression: house/flat number, building, street, locality, and city/state **when part of that address**. | A city/state alone; the PIN code and its cue (labeled separately); text across a sentence boundary. |
| `POSTAL_CODE` | Six-digit PIN-like value **with** an address/postal cue (`PIN`, `pincode`, `postal`, `पिन`, `पिनकोड`) or inside an address. | Six-digit numbers without such context (amounts, codes) — these are negatives. |
| `ID_LIKE` | Identifier-format token in explicit ID context (`aadhaar`, `aadhar`, `आधार`, `ID`, `PAN`, `पहचान`): 12-digit groups, PAN-like `AAAAA9999A`. Whole formatted token. | Cue words; IDs without ID context; any claim of validity. |

**Not labeled in v1.0:** generic locations/organisations, dates of birth, bank/card numbers, URLs, passwords (plan §8.1).

## 4. Edge cases

- Repeated mentions: label every mention separately.
- Coordinated names (`Sita aur Ravi`, `Sita and Ravi`): two spans; the conjunction is outside.
- Adjacent entities with no separator are still separate spans.
- Name at sentence start or after an emoji: same rules; emoji is never inside a span.
- Mixed-digit numbers (Latin + Devanagari digits in one value) are allowed only as a declared perturbation and labeled normally.
- Negative controls: ~20% of prompts per slice have **no** gold entity and may contain distractors (amounts, years, product codes, city names).

## 5. Ambiguity

If two careful readings disagree (e.g. a word that may be a name or a common noun), set `qc.ambiguous = true` with a reason code (`name_or_word`, `address_extent`, `id_context`, `other`). Ambiguous records are **excluded from the strict test set** and their count is reported. Do not resolve ambiguity by consulting detector output.

## 6. Record schema (JSONL, one prompt per line; plan §11.4)

```json
{"record_id": "s3-f0021-r03", "template_family_id": "f0021", "slice": "S3",
 "text": "Mera naam Sita Rao hai. Email demo@example.invalid.",
 "gold": [{"start": 10, "end": 18, "label": "PERSON"}, {"start": 30, "end": 50, "label": "EMAIL"}],
 "difficulty": ["romanized_cue", "two_entities"], "split": "dev", "synthetic": true,
 "generator_version": "1.0", "guide_version": "1.0",
 "qc": {"ambiguous": false, "review": "generator_validated"}}
```

`qc.review` ∈ `generator_validated` | `owner_reviewed` | `owner_reviewed_romanized` (see §8). The validator enforces §2 rules, known labels, unique IDs, slice rule, and that a `template_family_id` never crosses splits.

## 7. Fictional values

Emails: `@example.invalid` / reserved example domains. Names: invented, from a fixed list in both scripts (romanization policy §4). Phones: format-valid generated values stay in git-ignored `data/private_generated/`; public examples use obviously fake values (e.g. `9000000000`). IDs: format-only, non-valid patterns. PIN codes are never paired with real street addresses.

## 8. Human verification — honest limits

- The owner cannot read Devanagari (D12). **S2 and S4 Devanagari labels are `generator_validated`, not human-verified**, unless that changes and is recorded.
- The owner reviews S3 (Hinglish, Latin script) directly → `owner_reviewed`.
- Optional: Devanagari text rendered to Roman script by an offline, license-checked transliteration tool for meaning review → `owner_reviewed_romanized` (not equivalent to fluent review).
- No external annotators or participants (D03). Any paper must state these limits.
