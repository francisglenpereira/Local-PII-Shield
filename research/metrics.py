"""W12: metric definitions exactly as fixed in docs/EVALUATION_PLAN.md (exp-v1)."""
from __future__ import annotations

import random
from collections import defaultdict

LABELS = ('PERSON', 'EMAIL', 'PHONE', 'ADDRESS', 'POSTAL_CODE', 'ID_LIKE')
SLICES = ('S1', 'S2', 'S3', 'S4')


def _prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * p * r / (p + r) if p is not None and r is not None and p + r else (0.0 if p is not None and r is not None else None)
    return {'tp': tp, 'fp': fp, 'fn': fn, 'precision': p, 'recall': r, 'f1': f}


def _iou(a, b) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    return inter / (max(a[1], b[1]) - min(a[0], b[0]))


def _record_counts(rec: dict, preds: list[tuple[int, int, str]]) -> dict:
    gold = {(g['start'], g['end'], g['label']) for g in rec['gold']}
    pred = set(preds)
    tp = gold & pred
    c = defaultdict(int)
    for s, e, l in tp:
        c[f'tp|{l}'] += 1
    for s, e, l in pred - tp:
        c[f'fp|{l}'] += 1
    for s, e, l in gold - tp:
        c[f'fn|{l}'] += 1
    # relaxed: same label, IoU >= 0.5, greedy one-to-one by IoU
    pairs = sorted(((_iou(g, p), g, p) for g in gold for p in pred if g[2] == p[2] and _iou(g, p) >= 0.5), reverse=True)
    used_g, used_p = set(), set()
    for _, g, p in pairs:
        if g not in used_g and p not in used_p:
            used_g.add(g); used_p.add(p)
    c['relaxed_tp'] = len(used_g)
    covered = set()
    for s, e, _ in pred:
        covered.update(range(s, e))
    gold_chars = set()
    for s, e, l in gold:
        gold_chars.update(range(s, e))
        if not set(range(s, e)) <= covered:
            c[f'leak|{l}'] += 1
    c['gold'] = len(gold)
    c['leaked'] = sum(v for k, v in c.items() if k.startswith('leak|'))
    c['pii_prompt'] = int(bool(gold))
    c['leaked_prompt'] = int(c['leaked'] > 0)
    c['pii_free_prompt'] = int(not gold)
    c['false_redaction_prompt'] = int(not gold and bool(pred))
    c['pred_chars'] = sum(e - s for s, e, _ in pred)
    c['pred_chars_outside_gold'] = sum(1 for s, e, _ in pred for i in range(s, e) if i not in gold_chars)
    return c


def _summary(c: dict) -> dict:
    tp = sum(v for k, v in c.items() if k.startswith('tp|'))
    fp = sum(v for k, v in c.items() if k.startswith('fp|'))
    fn = sum(v for k, v in c.items() if k.startswith('fn|'))
    out = _prf(tp, fp, fn)
    out.update({
        'relaxed_tp': c['relaxed_tp'],
        'relaxed_recall': c['relaxed_tp'] / (tp + fn) if tp + fn else None,
        'gold_entities': c['gold'], 'leaked_entities': c['leaked'],
        'entity_leakage_rate': c['leaked'] / c['gold'] if c['gold'] else None,
        'pii_prompts': c['pii_prompt'], 'leaked_prompts': c['leaked_prompt'],
        'prompt_leakage_rate': c['leaked_prompt'] / c['pii_prompt'] if c['pii_prompt'] else None,
        'pii_free_prompts': c['pii_free_prompt'], 'falsely_redacted_prompts': c['false_redaction_prompt'],
        'false_redaction_rate': c['false_redaction_prompt'] / c['pii_free_prompt'] if c['pii_free_prompt'] else None,
        'chars_outside_gold_rate': c['pred_chars_outside_gold'] / c['pred_chars'] if c['pred_chars'] else None,
    })
    return out


def _add(total: dict, c: dict) -> None:
    for k, v in c.items():
        total[k] = total.get(k, 0) + v


def evaluate(records: list[dict], preds: dict[str, list[tuple[int, int, str]]]) -> dict:
    overall, per_slice = {}, {s: {} for s in SLICES}
    for rec in records:
        c = _record_counts(rec, [tuple(p) for p in preds.get(rec['record_id'], [])])
        _add(overall, c)
        _add(per_slice[rec['slice']], c)
    per_class = {}
    for l in LABELS:
        tp, fp, fn = (overall.get(f'{k}|{l}', 0) for k in ('tp', 'fp', 'fn'))
        d = _prf(tp, fp, fn)
        d['leaked'] = overall.get(f'leak|{l}', 0)
        d['gold'] = tp + fn
        d['entity_leakage_rate'] = d['leaked'] / d['gold'] if d['gold'] else None
        per_class[l] = d
    defaults = {'relaxed_tp': 0, 'gold': 0, 'leaked': 0, 'pii_prompt': 0, 'leaked_prompt': 0, 'pii_free_prompt': 0,
                'false_redaction_prompt': 0, 'pred_chars': 0, 'pred_chars_outside_gold': 0}
    return {'overall': _summary({**defaults, **overall}),
            'per_slice': {s: _summary({**defaults, **c}) for s, c in per_slice.items() if c},
            'per_class': per_class}


def bootstrap(records: list[dict], preds_by_method: dict[str, dict], resamples: int = 1000, seed: int = 2026) -> dict:
    """95% percentile CIs over template-family resamples, plus paired differences between methods."""
    families: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        families[rec['template_family_id']].append(rec)
    fam_ids = sorted(families)
    per_fam = {m: {f: {} for f in fam_ids} for m in preds_by_method}
    for m, preds in preds_by_method.items():
        for f in fam_ids:
            for rec in families[f]:
                _add(per_fam[m][f], _record_counts(rec, [tuple(p) for p in preds.get(rec['record_id'], [])]))
    rng = random.Random(seed)
    stats = {m: {'f1': [], 'recall': [], 'entity_leakage_rate': []} for m in preds_by_method}
    methods = list(preds_by_method)
    diffs = {f'{a}-{b}': {'f1': [], 'entity_leakage_rate': []} for a in methods for b in methods if a != b}
    for _ in range(resamples):
        sample = [rng.choice(fam_ids) for _ in fam_ids]
        vals = {}
        for m in methods:
            tot = {'relaxed_tp': 0, 'gold': 0, 'leaked': 0, 'pii_prompt': 0, 'leaked_prompt': 0, 'pii_free_prompt': 0,
                   'false_redaction_prompt': 0, 'pred_chars': 0, 'pred_chars_outside_gold': 0}
            for f in sample:
                _add(tot, per_fam[m][f])
            s = _summary(tot)
            vals[m] = s
            for k in stats[m]:
                if s[k] is not None:
                    stats[m][k].append(s[k])
        for key in diffs:
            a, b = key.split('-')
            for k in diffs[key]:
                if vals[a][k] is not None and vals[b][k] is not None:
                    diffs[key][k].append(vals[a][k] - vals[b][k])

    def ci(xs):
        if not xs:
            return None
        xs = sorted(xs)
        return (round(xs[int(0.025 * (len(xs) - 1))], 4), round(xs[int(0.975 * (len(xs) - 1))], 4))
    out = {m: {k: ci(v) for k, v in stats[m].items()} for m in methods}
    out['paired_diff'] = {k: {kk: ci(vv) for kk, vv in v.items()} for k, v in diffs.items()}
    out['families'] = len(fam_ids)
    out['resamples'] = resamples
    return out
