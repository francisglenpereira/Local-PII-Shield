"""Generate LaTeX tables/figure data/number macros for paper/main.tex from recorded exp-v1 artifacts.

  python research/make_paper_assets.py
Reads results/exp-v1/test_metrics.json (+ B1 predictions) and the dataset manifest; writes paper/generated/*.tex.
No numbers are typed by hand into the paper; re-running this script must reproduce the committed files.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'research'))
import metrics as M  # noqa: E402
from run_benchmarks import load_split  # noqa: E402

OUT = ROOT / 'paper' / 'generated'
NAMES = {'B0': 'B0 naive regex', 'B1': 'B1 Presidio$^\\dagger$', 'B2': 'B2 rules', 'B3': 'B3 GLiNER',
         'B4': 'B4 hybrid', 'A1': 'A1 (B4 w/o cues)'}
pct = lambda x: '--' if x is None else f'{100 * x:.1f}'
ci = lambda c: '' if not c else f' [{100 * c[0]:.1f}, {100 * c[1]:.1f}]'


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    r = json.loads((ROOT / 'results' / 'exp-v1' / 'test_metrics.json').read_text(encoding='utf-8'))
    b1 = json.loads((ROOT / 'results' / 'exp-v1' / 'test_predictions_B1.json').read_text(encoding='utf-8'))
    saved = json.loads((ROOT / 'results' / 'exp-v1' / 'test_predictions.json').read_text(encoding='utf-8'))
    records = load_split('test')
    res = dict(r['methods'])
    res['B1'] = M.evaluate(records, b1['predictions'])
    boot = dict(r['bootstrap'])
    post = M.bootstrap(records, {'B1': b1['predictions'], 'B2': saved['B2'], 'B4': saved['B4']})
    boot['B1'] = post['B1']
    lat = dict(r['latency_ms']); lat['B1'] = b1['latency_ms']
    manifest = json.loads((ROOT / 'data' / 'manifests' / 'dataset_v1.json').read_text(encoding='utf-8'))

    rows = []
    for m in ('B0', 'B1', 'B2', 'B3', 'B4', 'A1'):
        o, c = res[m]['overall'], boot[m]
        rows.append(f"{NAMES[m]} & {pct(o['precision'])} & {pct(o['recall'])} & {pct(o['f1'])}{ci(c['f1'])} & "
                    f"{pct(o['entity_leakage_rate'])}{ci(c['entity_leakage_rate'])} & {pct(o['false_redaction_rate'])} & "
                    f"{lat[m]['p50']:.2f} \\\\")
    (OUT / 'results_rows.tex').write_text('\n'.join(rows) + '\n', encoding='utf-8')

    crow = []
    for m in ('B2', 'B3', 'B4'):
        pc = res[m]['per_class']
        crow.append(NAMES[m] + ' & ' + ' & '.join(f"{pct(pc[l]['f1'])}/{pct(pc[l]['entity_leakage_rate'])}" for l in M.LABELS) + ' \\\\')
    (OUT / 'class_rows.tex').write_text('\n'.join(crow) + '\n', encoding='utf-8')

    plots = []
    for m in ('B1', 'B2', 'B3', 'B4'):
        coords = ' '.join(f"({s},{100 * res[m]['per_slice'][s]['entity_leakage_rate']:.1f})" for s in M.SLICES)
        plots.append(f"\\addplot coordinates {{{coords}}};")
    (OUT / 'slice_leakage_plots.tex').write_text('\n'.join(plots) + '\n', encoding='utf-8')

    d = r['bootstrap']['paired_diff']
    o4, o2, o3, o1 = (res[k]['overall'] for k in ('B4', 'B2', 'B3', 'B1'))
    mac = {
        'NTest': len(records), 'NTestFam': r['bootstrap']['families'], 'NDev': manifest['files']['dev']['records'],
        'NChal': manifest['files']['challenge']['records'],
        'BfourFone': pct(o4['f1']), 'BtwoFone': pct(o2['f1']), 'BthreeFone': pct(o3['f1']), 'BoneFone': pct(o1['f1']),
        'BfourLeak': pct(o4['entity_leakage_rate']), 'BtwoLeak': pct(o2['entity_leakage_rate']),
        'BthreeLeak': pct(o3['entity_leakage_rate']), 'BoneLeak': pct(o1['entity_leakage_rate']),
        'BfourFR': pct(o4['false_redaction_rate']), 'BthreeFR': pct(o3['false_redaction_rate']),
        'BfourPromptLeak': pct(o4['prompt_leakage_rate']),
        'DiffLeakFourTwoLo': f"{-100 * d['B4-B2']['entity_leakage_rate'][1]:.1f}",
        'DiffLeakFourTwoHi': f"{-100 * d['B4-B2']['entity_leakage_rate'][0]:.1f}",
        'DiffFoneFourTwoLo': f"{100 * d['B4-B2']['f1'][0]:.1f}", 'DiffFoneFourTwoHi': f"{100 * d['B4-B2']['f1'][1]:.1f}",
        'DiffLeakFourOneLo': f"{-100 * post['paired_diff']['B4-B1']['entity_leakage_rate'][1]:.1f}",
        'DiffLeakFourOneHi': f"{-100 * post['paired_diff']['B4-B1']['entity_leakage_rate'][0]:.1f}",
        'BthreeRecSTwo': pct(res['B3']['per_slice']['S2']['recall']), 'BthreeRecSFour': pct(res['B3']['per_slice']['S4']['recall']),
        'BfourLeakSOne': pct(res['B4']['per_slice']['S1']['entity_leakage_rate']),
        'BfourLeakSTwo': pct(res['B4']['per_slice']['S2']['entity_leakage_rate']),
        'BfourLeakSThree': pct(res['B4']['per_slice']['S3']['entity_leakage_rate']),
        'BfourLeakSFour': pct(res['B4']['per_slice']['S4']['entity_leakage_rate']),
        'BfourPersonLeak': pct(res['B4']['per_class']['PERSON']['entity_leakage_rate']),
        'BthreePsTwoLat': f"{lat['B3']['p50']:.0f}", 'BthreePninefiveLat': f"{lat['B3']['p95']:.0f}",
        'ModelLoad': f"{r['env']['model_load_s']:.1f}",
    }
    # ---- error analysis on B4 test predictions (descriptive; same frozen artifacts) ----
    b4 = saved['B4']
    deva = lambda t: any('ऀ' <= ch <= 'ॣ' or '॰' <= ch <= 'ॿ' for ch in t)
    devdig = lambda t: any('०' <= ch <= '९' for ch in t)
    per = {'deva': [0, 0], 'latin': [0, 0]}
    addr_cov, phone = [], {'dev': [0, 0], 'ascii': [0, 0]}
    for rec in records:
        covered = {i for s, e, _ in b4[rec['record_id']] for i in range(s, e)}
        for g in rec['gold']:
            span = range(g['start'], g['end']); surface = rec['text'][g['start']:g['end']]
            leaked = not set(span) <= covered
            if g['label'] == 'PERSON':
                k = 'deva' if deva(surface) else 'latin'; per[k][0] += 1; per[k][1] += leaked
            if g['label'] == 'ADDRESS':
                addr_cov.append(sum(i in covered for i in span) / len(span))
            if g['label'] == 'PHONE':
                k = 'dev' if devdig(surface) else 'ascii'; phone[k][0] += 1; phone[k][1] += leaked
    mac.update({
        'PersonDevaN': per['deva'][0], 'PersonDevaLeak': pct(per['deva'][1] / per['deva'][0]),
        'PersonLatinN': per['latin'][0], 'PersonLatinLeak': pct(per['latin'][1] / per['latin'][0]),
        'AddrMeanCov': pct(sum(addr_cov) / len(addr_cov)),
        'AddrHalfCov': pct(sum(c >= 0.5 for c in addr_cov) / len(addr_cov)),
        'AddrZeroCov': pct(sum(c == 0 for c in addr_cov) / len(addr_cov)),
        'PhoneDevN': phone['dev'][0], 'PhoneDevLeak': pct(phone['dev'][1] / phone['dev'][0]),
        'PhoneAsciiN': phone['ascii'][0], 'PhoneAsciiLeak': pct(phone['ascii'][1] / phone['ascii'][0]),
        'BfourRelaxedRecall': pct(o4['relaxed_recall']), 'BfourRecall': pct(o4['recall']),
    })
    (OUT / 'numbers.tex').write_text(''.join(f'\\newcommand{{\\{k}}}{{{v}}}\n' for k, v in mac.items()), encoding='utf-8')
    print('wrote', sorted(p.name for p in OUT.iterdir()))


if __name__ == '__main__':
    main()
