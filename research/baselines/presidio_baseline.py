"""B1: Presidio comparator (plan §12.2). Runs ONLY in the isolated .venv-presidio (numpy pin conflict).

  .\\.venv-presidio\\Scripts\\python.exe research\\baselines\\presidio_baseline.py --split test

Configuration (fixed, not tuned): presidio-analyzer 2.2.366, spaCy en_core_web_sm 3.8.0, language 'en'
(Presidio ships no Hindi NLP model -> Hindi/mixed text is a documented coverage limitation, not a
straw man). All predefined recognizers enabled, score_threshold 0.0 (Presidio default).
Mapping to project labels (others ignored): PERSON->PERSON, EMAIL_ADDRESS->EMAIL, PHONE_NUMBER->PHONE,
LOCATION->ADDRESS (closest; Presidio LOCATION is not a personal address), IN_AADHAAR/IN_PAN/
IN_PASSPORT/IN_VOTER->ID_LIKE. Overlaps resolved by score, then longer span.
Writes results/exp-v1/<split>_predictions_B1.json (git-ignored).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider

ROOT = Path(__file__).resolve().parents[2]
MAP = {'PERSON': 'PERSON', 'EMAIL_ADDRESS': 'EMAIL', 'PHONE_NUMBER': 'PHONE', 'LOCATION': 'ADDRESS',
       'IN_AADHAAR': 'ID_LIKE', 'IN_PAN': 'ID_LIKE', 'IN_PASSPORT': 'ID_LIKE', 'IN_VOTER': 'ID_LIKE'}


def main(split: str) -> None:
    info = json.loads((ROOT / 'data' / 'manifests' / 'dataset_v1.json').read_text(encoding='utf-8'))['files'][split]
    path = ROOT / info['path']
    if hashlib.sha256(path.read_bytes()).hexdigest() != info['sha256']:
        raise SystemExit('split file does not match frozen manifest')
    records = [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines()]
    nlp = NlpEngineProvider(nlp_configuration={'nlp_engine_name': 'spacy',
                                               'models': [{'lang_code': 'en', 'model_name': 'en_core_web_sm'}]}).create_engine()
    analyzer = AnalyzerEngine(nlp_engine=nlp, supported_languages=['en'])
    entities = [e for e in analyzer.get_supported_entities('en') if e in MAP]
    preds, lat = {}, []
    for rec in records:
        t = time.perf_counter()
        res = analyzer.analyze(text=rec['text'], language='en', entities=entities)
        lat.append(time.perf_counter() - t)
        cands = sorted(((r.score, r.end - r.start, r.start, r.end, MAP[r.entity_type]) for r in res), reverse=True)
        kept = []
        for _, _, s, e, label in cands:
            if not any(s < ke and ks < e for ks, ke, _ in kept):
                kept.append((s, e, label))
        preds[rec['record_id']] = sorted(kept)
    lat.sort()
    out = ROOT / 'results' / 'exp-v1' / f'{split}_predictions_B1.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'predictions': preds, 'enabled_entities': entities,
                               'latency_ms': {'p50': round(lat[len(lat) // 2] * 1000, 2),
                                              'p95': round(lat[int(0.95 * (len(lat) - 1))] * 1000, 2)}}), encoding='utf-8')
    print(split, len(records), 'records; enabled', entities, 'p50 ms', round(lat[len(lat) // 2] * 1000, 2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', required=True, choices=['dev', 'test', 'challenge'])
    main(ap.parse_args().split)
