"""W12/W13: run B0/B2/B3/B4/A1 on one frozen split of dataset_v1 (docs/EVALUATION_PLAN.md).

  python research/run_benchmarks.py --split dev|test|challenge [--exp exp-v1]

Raw predictions/metrics -> git-ignored results/<exp>/; aggregate table (no prompt text)
-> paper/tables/<exp>_<split>.md. Refuses to run if the split file's SHA-256 differs
from the committed manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'research'))
from pii.core import rules_detect  # noqa: E402
from pii.gliner_adapter import GlinerAdapter, MODEL_REV  # noqa: E402
from pii.hybrid import hybrid_merge  # noqa: E402
from baselines.naive_rules import naive_detect  # noqa: E402
import metrics as M  # noqa: E402

MANIFEST = ROOT / 'data' / 'manifests' / 'dataset_v1.json'
METHODS = ('B0', 'B2', 'B3', 'B4', 'A1')


def _tuples(ents):
    return [(e.start, e.end, e.label) for e in ents]


def load_split(split: str) -> list[dict]:
    info = json.loads(MANIFEST.read_text(encoding='utf-8'))['files'][split]
    path = ROOT / info['path']
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != info['sha256']:
        sys.exit(f'{split} file does not match frozen manifest ({digest})')
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def run(split: str, exp: str) -> dict:
    records = load_split(split)
    out_dir = ROOT / 'results' / exp
    out_dir.mkdir(parents=True, exist_ok=True)
    adapter = GlinerAdapter()
    t0 = time.perf_counter(); adapter.load(); load_s = time.perf_counter() - t0
    if adapter.state != 'ready':
        sys.exit(f'model not ready: {adapter.status()}')
    preds = {m: {} for m in METHODS}
    lat = {m: [] for m in METHODS}
    for rec in records:
        text, rid = rec['text'], rec['record_id']
        t = time.perf_counter(); preds['B0'][rid] = naive_detect(text); lat['B0'].append(time.perf_counter() - t)
        t = time.perf_counter(); b2 = rules_detect(text); lat['B2'].append(time.perf_counter() - t)
        t = time.perf_counter(); b3 = adapter.predict(text); t_b3 = time.perf_counter() - t; lat['B3'].append(t_b3)
        t = time.perf_counter(); b4 = hybrid_merge(text, b2, b3); lat['B4'].append(t_b3 + lat['B2'][-1] + time.perf_counter() - t)
        t = time.perf_counter(); a1 = hybrid_merge(text, rules_detect(text, use_context=False), b3)
        lat['A1'].append(t_b3 + time.perf_counter() - t)
        preds['B2'][rid], preds['B3'][rid], preds['B4'][rid], preds['A1'][rid] = map(_tuples, (b2, b3, b4, a1))
    results = {
        'experiment': exp, 'split': split, 'records': len(records),
        'env': {'python': platform.python_version(), 'os': platform.platform(), 'cpu': platform.processor(),
                'model_revision': MODEL_REV, 'threshold': adapter.threshold, 'model_load_s': round(load_s, 2)},
        'methods': {m: M.evaluate(records, preds[m]) for m in METHODS},
        'latency_ms': {m: {'p50': round(statistics.median(v) * 1000, 2),
                           'p95': round(statistics.quantiles(v, n=20)[18] * 1000, 2),
                           'mean': round(statistics.fmean(v) * 1000, 2)} for m, v in lat.items()},
        'bootstrap': M.bootstrap(records, preds),
        'not_run': {'B1': 'Presidio not installed (W07 pending); no result reported'},
    }
    (out_dir / f'{split}_metrics.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
    (out_dir / f'{split}_predictions.json').write_text(json.dumps(preds), encoding='utf-8')
    write_table(results, ROOT / 'paper' / 'tables' / f'{exp}_{split}.md')
    return results


def _f(x, pct=True):
    return '—' if x is None else (f'{100 * x:.1f}' if pct else f'{x}')


def write_table(r: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    b = r['bootstrap']
    lines = [f"# {r['experiment']} — `{r['split']}` split ({r['records']} synthetic prompts, {b['families']} template families)",
             '', 'Synthetic template data only; not evidence about real prompts. Devanagari labels generator-validated, not human-verified.',
             f"Model load {r['env']['model_load_s']} s; GLiNER threshold {r['env']['threshold']} (untuned). B1 (Presidio) not run.", '',
             '| Method | P | R | F1 [95% CI] | Entity leakage % [95% CI] | Prompt leakage % | False-redaction % (PII-free) | p50 ms | p95 ms |',
             '|---|---|---|---|---|---|---|---|---|']
    for m, res in r['methods'].items():
        o, ci, la = res['overall'], b[m], r['latency_ms'][m]
        f1ci = '' if not ci['f1'] else f" [{_f(ci['f1'][0])}–{_f(ci['f1'][1])}]"
        lkci = '' if not ci['entity_leakage_rate'] else f" [{_f(ci['entity_leakage_rate'][0])}–{_f(ci['entity_leakage_rate'][1])}]"
        lines.append(f"| {m} | {_f(o['precision'])} | {_f(o['recall'])} | {_f(o['f1'])}{f1ci} | {_f(o['entity_leakage_rate'])}{lkci} | "
                     f"{_f(o['prompt_leakage_rate'])} | {_f(o['false_redaction_rate'])} | {la['p50']} | {la['p95']} |")
    lines += ['', '## Paired differences (95% CI, family bootstrap)', '', '| Comparison | ΔF1 (pts) | ΔEntity leakage (pts) |', '|---|---|---|']
    for key in ('B4-B2', 'B4-B3', 'B4-A1'):
        d = b['paired_diff'][key]
        fmt = lambda c: '—' if not c else f'{100 * c[0]:+.1f} to {100 * c[1]:+.1f}'
        lines.append(f"| {key} | {fmt(d['f1'])} | {fmt(d['entity_leakage_rate'])} |")
    lines += ['', '## Recall / entity leakage by slice (%)', '', '| Method | ' + ' | '.join(M.SLICES) + ' |', '|---|' + '---|' * 4]
    for m, res in r['methods'].items():
        cells = [f"{_f(res['per_slice'][s]['recall'])} / {_f(res['per_slice'][s]['entity_leakage_rate'])}" for s in M.SLICES]
        lines.append(f'| {m} | ' + ' | '.join(cells) + ' |')
    lines += ['', '## F1 / entity leakage by class (%)', '', '| Method | ' + ' | '.join(M.LABELS) + ' |', '|---|' + '---|' * len(M.LABELS)]
    for m, res in r['methods'].items():
        cells = [f"{_f(res['per_class'][l]['f1'])} / {_f(res['per_class'][l]['entity_leakage_rate'])}" for l in M.LABELS]
        lines.append(f'| {m} | ' + ' | '.join(cells) + ' |')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', required=True, choices=['dev', 'test', 'challenge'])
    ap.add_argument('--exp', default='exp-v1')
    a = ap.parse_args()
    res = run(a.split, a.exp)
    print(json.dumps({m: {k: res['methods'][m]['overall'][k] for k in ('f1', 'recall', 'entity_leakage_rate')}
                      for m in METHODS}, indent=1))
