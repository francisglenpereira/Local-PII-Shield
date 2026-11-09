"""Score the post-hoc B1 (Presidio) predictions with the exp-v1 metric code (exp-v1b).

  python research/score_b1.py --split test
Uses saved exp-v1 predictions for B2/B4 (no re-run) and results/exp-v1/<split>_predictions_B1.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'research'))
import metrics as M  # noqa: E402
from run_benchmarks import load_split  # noqa: E402


def main(split: str) -> None:
    records = load_split(split)
    saved = json.loads((ROOT / 'results' / 'exp-v1' / f'{split}_predictions.json').read_text(encoding='utf-8'))
    b1 = json.loads((ROOT / 'results' / 'exp-v1' / f'{split}_predictions_B1.json').read_text(encoding='utf-8'))
    preds = {'B1': b1['predictions'], 'B2': saved['B2'], 'B4': saved['B4']}
    res = {m: M.evaluate(records, p) for m, p in preds.items()}
    boot = M.bootstrap(records, preds)
    pct = lambda x: '—' if x is None else f'{100 * x:.1f}'
    ci = lambda c: '—' if not c else f'{100 * c[0]:+.1f} to {100 * c[1]:+.1f}'
    lines = [f'# exp-v1b (post-hoc B1 Presidio addition) — `{split}` ({len(records)} prompts)', '',
             'B1 was listed as not run in the exp-v1 plan; it was added afterwards with a fixed, untuned configuration '
             '(presidio-analyzer 2.2.366, spaCy en_core_web_sm 3.8.0, language "en"; enabled entities: '
             f"{', '.join(sorted(b1['enabled_entities']))}). Presidio has no Hindi model: S2/S4 results reflect a "
             'coverage limitation. LOCATION is mapped to ADDRESS. Synthetic data only.', '',
             '| Method | P | R | F1 | Entity leakage % | False redaction % | p50 ms |', '|---|---|---|---|---|---|---|']
    for m in preds:
        o = res[m]['overall']
        lat = b1['latency_ms']['p50'] if m == 'B1' else '(see exp-v1 table)'
        lines.append(f"| {m} | {pct(o['precision'])} | {pct(o['recall'])} | {pct(o['f1'])} | {pct(o['entity_leakage_rate'])} | "
                     f"{pct(o['false_redaction_rate'])} | {lat} |")
    lines += ['', '| Paired (family bootstrap 95% CI) | ΔF1 (pts) | ΔEntity leakage (pts) |', '|---|---|---|']
    for key in ('B4-B1', 'B2-B1'):
        d = boot['paired_diff'][key]
        lines.append(f"| {key} | {ci(d['f1'])} | {ci(d['entity_leakage_rate'])} |")
    lines += ['', '| B1 by slice | ' + ' | '.join(M.SLICES) + ' |', '|---|' + '---|' * 4,
              '| recall / leakage % | ' + ' | '.join(f"{pct(res['B1']['per_slice'][s]['recall'])} / "
                                                   f"{pct(res['B1']['per_slice'][s]['entity_leakage_rate'])}" for s in M.SLICES) + ' |']
    out = ROOT / 'paper' / 'tables' / f'exp-v1b_{split}.md'
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', required=True, choices=['dev', 'test', 'challenge'])
    main(ap.parse_args().split)
