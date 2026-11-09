"""W10/W11: deterministic synthetic dataset generator, family-disjoint split, challenge set.

  python research/generate_dataset.py            # writes data/private_generated/dataset_v1/*.jsonl
                                                 # and data/manifests/dataset_v1.json
Gold offsets are recorded at insertion time (never recovered with .find()). Records follow
docs/ANNOTATION_GUIDE.md v1.0; Hinglish spellings follow docs/ROMANIZATION_POLICY.md v1.0.
Generated phone numbers are format-valid and could coincide with real numbers, so record
files stay git-ignored; only counts and hashes are committed.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataset_templates import (CHALLENGE_FAMILIES, EMAIL_DOMAINS, FAMILIES, HINGLISH_LEXICON,  # noqa: E402
                               HINGLISH_VARIANTS, LOCALITIES, NAMES, STREETS)

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / 'data' / 'private_generated' / 'dataset_v1'
MANIFEST = ROOT / 'data' / 'manifests' / 'dataset_v1.json'
SEED = 2026
GENERATOR_VERSION = '1.0'
GUIDE_VERSION = '1.0'
SLICES = ('S1', 'S2', 'S3', 'S4')
RENDERS_MAIN, RENDERS_CHALLENGE = 30, 15
DEV_POSITIVE_FAMILIES, DEV_NEGATIVE_FAMILIES = 6, 2   # 8 of 25 families (~30%) -> dev
SLOT_LABEL = {'PERSON': 'PERSON', 'PERSON2': 'PERSON', 'EMAIL': 'EMAIL', 'PHONE': 'PHONE', 'PIN': 'POSTAL_CODE',
              'ID': 'ID_LIKE', 'PAN': 'ID_LIKE', 'ADDRESS': 'ADDRESS', 'AMOUNT': None, 'YEAR': None, 'ORDER': None}
LABELS = {'PERSON', 'EMAIL', 'PHONE', 'ADDRESS', 'POSTAL_CODE', 'ID_LIKE'}
DEV_DIGITS = str.maketrans('0123456789', '०१२३४५६७८९')
_SLOT = re.compile(r'(\{[A-Z0-9]+\})')
# Devanagari letters/marks only: digit script is a separate perturbation (ROMANIZATION_POLICY §3).
_DEVANAGARI = re.compile('[ऀ-ॣ॰-ॿ]')
_LATIN = re.compile('[A-Za-z]')


class Renderer:
    def __init__(self, rng: random.Random, slice_id: str):
        self.rng, self.slice, self.difficulty = rng, slice_id, set()
        self.dev_digit_p = {'S1': 0.0, 'S2': 0.4, 'S3': 0.1, 'S4': 0.4}[slice_id]
        self.names = rng.sample(NAMES, 2)
        self.lowercase = slice_id in ('S1', 'S3') and rng.random() < 0.1
        if self.lowercase:
            self.difficulty.add('lowercase_name')

    def digits(self, s: str) -> str:
        if self.rng.random() < self.dev_digit_p:
            self.difficulty.add('devanagari_digits')
            return s.translate(DEV_DIGITS)
        return s

    def value(self, slot: str) -> str:
        r, devanagari = self.rng, self.slice in ('S2', 'S4')
        if slot in ('PERSON', 'PERSON2'):
            latin, deva = self.names[0 if slot == 'PERSON' else 1]
            name = deva if devanagari else latin
            return name.lower() if self.lowercase else name
        if slot == 'EMAIL':
            first, last = r.choice(NAMES)[0].lower().split()
            return f'{first}.{last}{r.randint(1, 99)}@{r.choice(EMAIL_DOMAINS)}'
        if slot == 'PHONE':
            d = r.choice('6789') + ''.join(r.choice('0123456789') for _ in range(9))
            fmt = r.choice(['plain', 'plus91', 'split', 'hyphen', 'plus91hyphen'])
            if fmt != 'plain':
                self.difficulty.add('phone_format')
            s = {'plain': d, 'plus91': f'+91 {d[:5]} {d[5:]}', 'split': f'{d[:5]} {d[5:]}',
                 'hyphen': f'{d[:5]}-{d[5:]}', 'plus91hyphen': f'+91-{d}'}[fmt]
            return self.digits(s)
        if slot == 'PIN':
            return self.digits(str(r.randint(110001, 855999)))
        if slot == 'ID':  # leading 0/1: deliberately not a valid Aadhaar format (plan §8.3)
            d = r.choice('01') + ''.join(r.choice('0123456789') for _ in range(11))
            sep = r.choice([' ', '-', ''])
            return self.digits(sep.join([d[:4], d[4:8], d[8:]]))
        if slot == 'PAN':
            letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
            return ''.join(r.choice(letters) for _ in range(5)) + f'{r.randint(0, 9999):04d}' + r.choice(letters)
        if slot == 'ADDRESS':
            street, loc = r.choice(STREETS), r.choice(LOCALITIES)
            i = 1 if devanagari else 0
            return f'{r.randint(1, 250)} {street[i]}, {loc[i]}'
        if slot == 'AMOUNT':
            self.difficulty.add('numeric_distractor')
            return self.digits(str(r.randint(100000, 999999)))
        if slot == 'YEAR':
            return self.digits(str(r.randint(2019, 2026)))
        if slot == 'ORDER':
            return self.digits(str(r.randint(10000, 99999)))
        raise KeyError(slot)

    def literal(self, s: str) -> str:
        if self.slice == 'S3' and self.spelling:
            s = re.sub(r'\b(' + '|'.join(HINGLISH_VARIANTS) + r')\b', lambda m: HINGLISH_VARIANTS[m.group(1)], s)
        return s

    def render(self, template: str) -> tuple[str, list[dict]]:
        self.spelling = self.slice == 'S3' and self.rng.random() < 0.3
        if self.spelling:
            self.difficulty.add('spelling_variant')
        text, gold = '', []
        if self.rng.random() < 0.1:
            text = self.rng.choice(['😀 ', '🙏 ', '👋 '])
            self.difficulty.add('emoji')
        for part in _SLOT.split(template):
            if _SLOT.fullmatch(part):
                slot = part[1:-1]
                value = self.value(slot)
                start = len(text)
                text += value
                if SLOT_LABEL[slot]:
                    gold.append({'start': start, 'end': len(text), 'label': SLOT_LABEL[slot]})
            else:
                text += self.literal(part)
        for g in gold:  # offsets verified at insertion time
            assert text[g['start']:g['end']] == text[g['start']:g['end']].strip()
        return text, gold


def _records(families: dict, renders: int, rng: random.Random, prefix: str) -> list[dict]:
    out = []
    for fam_id in sorted(families):
        for slice_id in SLICES:
            for k in range(renders):
                r = Renderer(rng, slice_id)
                text, gold = r.render(families[fam_id][slice_id])
                diff = sorted(r.difficulty | ({'no_pii'} if not gold else set()) | ({'multi_entity'} if len(gold) > 1 else set()))
                out.append({'record_id': f'{prefix}{slice_id.lower()}-{fam_id}-r{k:03d}', 'template_family_id': fam_id,
                            'slice': slice_id, 'text': text, 'gold': gold, 'difficulty': diff, 'split': None,
                            'synthetic': True, 'generator_version': GENERATOR_VERSION, 'guide_version': GUIDE_VERSION,
                            'qc': {'ambiguous': False,
                                   'review': 'generator_validated'}})
    return out


def family_split(rng: random.Random) -> dict[str, str]:
    pos = sorted(f for f in FAMILIES if f.startswith('f'))
    neg = sorted(f for f in FAMILIES if f.startswith('n'))
    rng.shuffle(pos), rng.shuffle(neg)
    dev = set(pos[:DEV_POSITIVE_FAMILIES]) | set(neg[:DEV_NEGATIVE_FAMILIES])
    return {f: ('dev' if f in dev else 'test') for f in FAMILIES}


def generate(seed: int = SEED) -> dict[str, list[dict]]:
    rng = random.Random(seed)
    split_of = family_split(rng)
    main = _records(FAMILIES, RENDERS_MAIN, rng, '')
    for rec in main:
        rec['split'] = split_of[rec['template_family_id']]
    challenge = _records(CHALLENGE_FAMILIES, RENDERS_CHALLENGE, random.Random(seed + 1), 'ch-')
    for rec in challenge:
        rec['split'] = 'challenge'
    return {'dev': [r for r in main if r['split'] == 'dev'], 'test': [r for r in main if r['split'] == 'test'],
            'challenge': challenge}


def validate(records: list[dict]) -> list[str]:
    """ANNOTATION_GUIDE §1, §2, §6 checks. Returns human-readable errors (empty = valid)."""
    errors, seen, family_splits = [], set(), {}
    for rec in records:
        rid, text, slice_id = rec.get('record_id'), rec.get('text', ''), rec.get('slice')
        if rid in seen:
            errors.append(f'{rid}: duplicate record_id')
        seen.add(rid)
        family_splits.setdefault(rec.get('template_family_id'), set()).add(rec.get('split'))
        if rec.get('synthetic') is not True:
            errors.append(f'{rid}: not marked synthetic')
        if any(0x0C80 <= ord(c) <= 0x0CFF for c in text):
            errors.append(f'{rid}: Kannada code point')
        prev_end, entity_mask = 0, [False] * len(text)
        for g in rec.get('gold', []):
            s, e, label = g.get('start'), g.get('end'), g.get('label')
            if label not in LABELS:
                errors.append(f'{rid}: unknown label {label}')
            if not (isinstance(s, int) and isinstance(e, int) and 0 <= s < e <= len(text)):
                errors.append(f'{rid}: bad offsets'); continue
            if s < prev_end:
                errors.append(f'{rid}: overlapping or unsorted gold')
            surface = text[s:e]
            if surface != surface.strip() or surface.strip('.,;:!?।()"\'') != surface:
                errors.append(f'{rid}: span has whitespace/punctuation edge')
            prev_end = e
            if label in ('EMAIL', 'ID_LIKE'):
                entity_mask[s:e] = [True] * (e - s)
        outside = ''.join(c for c, m in zip(text, entity_mask) if not m)
        has_deva, has_latin_out = bool(_DEVANAGARI.search(text)), bool(_LATIN.search(outside))
        words = set(re.findall(r'[a-z]+', text.lower()))
        if slice_id == 'S1' and has_deva:
            errors.append(f'{rid}: S1 contains Devanagari')
        elif slice_id == 'S2' and (not has_deva or has_latin_out):
            errors.append(f'{rid}: S2 must be Devanagari (Latin only inside EMAIL/ID)')
        elif slice_id == 'S3' and (has_deva or not words & HINGLISH_LEXICON):
            errors.append(f'{rid}: S3 must be Latin with a Hinglish lexicon word')
        elif slice_id == 'S4' and not (has_deva and _LATIN.search(text)):
            errors.append(f'{rid}: S4 needs Devanagari and Latin words')
        elif slice_id not in ('S1', 'S2', 'S3', 'S4'):
            errors.append(f'{rid}: unknown slice')
    errors += [f'family {f} crosses splits {sorted(s)}' for f, s in family_splits.items() if len(s) > 1]
    return errors


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    data = generate()
    all_records = [r for recs in data.values() for r in recs]
    errors = validate(all_records)
    if errors:
        sys.exit('validation failed:\n' + '\n'.join(errors[:20]))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    files = {}
    for split, recs in data.items():
        path = OUT_DIR / f'{split}.jsonl'
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in recs), encoding='utf-8', newline='\n')
        files[split] = {'path': str(path.relative_to(ROOT)).replace('\\', '/'), 'sha256': _sha256(path), 'records': len(recs)}
    lengths = [len(r['text']) for r in all_records]
    counts = {split: {s: {'records': sum(r['slice'] == s for r in recs),
                          'no_pii': sum(r['slice'] == s and not r['gold'] for r in recs),
                          'families': len({r['template_family_id'] for r in recs if r['slice'] == s})}
                      for s in SLICES} for split, recs in data.items()}
    labels = {split: {lab: sum(g['label'] == lab for r in recs for g in r['gold']) for lab in sorted(LABELS)}
              for split, recs in data.items()}
    try:
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = 'unknown'
    manifest = {
        'dataset': 'dataset_v1', 'seed': SEED, 'generator_version': GENERATOR_VERSION, 'guide_version': GUIDE_VERSION,
        'generator_sha256': {p: _sha256(Path(__file__).parent / p) for p in ('generate_dataset.py', 'dataset_templates.py')},
        'source_commit_at_generation': commit, 'files': files,
        'split_families': {split: sorted({r['template_family_id'] for r in recs}) for split, recs in data.items()},
        'counts': counts, 'gold_entities': labels,
        'length_codepoints': {'median': statistics.median(lengths), 'p95': statistics.quantiles(lengths, n=20)[18],
                              'max': max(lengths)},
        'human_review': 'none: all records generator_validated (D12); challenge authored by the agent with '
                        'separate templates before any tuning (D11 deviation, advisor approval pending)',
        'validation_errors': 0,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: manifest[k] for k in ('files', 'gold_entities', 'length_codepoints')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
