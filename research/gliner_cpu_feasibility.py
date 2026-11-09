"""W04: GLiNER multi v2.1 CPU feasibility probe (NOT an accuracy benchmark).

  python research/gliner_cpu_feasibility.py download   # one-time, needs internet
  python research/gliner_cpu_feasibility.py bench      # offline; sockets blocked

Model files go to git-ignored models/; raw measurements to git-ignored results/w04/.
Prompts are fictional demo strings; predictions here say nothing about accuracy.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import platform
import shutil
import socket
import statistics
import sys
import time
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_ID = 'urchade/gliner_multi-v2.1'
MODEL_REV = '443d26d654e0324125a96bebd8e796c14ff2efe6'
WEIGHTS_SHA256 = '2100142f31627531497850659dcb3821c99d5e71c08a8e01a98e4b11ef32a199'
TOKENIZER_ID = 'microsoft/mdeberta-v3-base'
TOKENIZER_REV = 'a0484667b22365f84929a935b5e50a51f71f159d'
MODEL_DIR = ROOT / 'models' / 'gliner_multi-v2.1'
HF_HOME = ROOT / 'models' / 'hf_home'
OUT_DIR = ROOT / 'results' / 'w04'

# Plan §8.4 label prompts -> canonical labels (unknown labels are ignored, never cast).
LABELS = {'person': 'PERSON', 'address': 'ADDRESS', 'phone number': 'PHONE', 'email': 'EMAIL',
          'postal code': 'POSTAL_CODE', 'national id number': 'ID_LIKE'}
THRESHOLD = 0.5
WARMUP, ITERATIONS = 3, 10

# Fictional, non-routable demo prompts (2 per slice). Not a dataset; not for accuracy claims.
PROMPTS = [
    ('S1', 'My name is Ravi Kumar and my email is ravi@example.invalid. Call me on 9000000000.'),
    ('S1', 'Please send the parcel to Asha Demo, 12 Fictional Lane, Demo Nagar, PIN 560001.'),
    ('S2', 'मेरा नाम सीता राव है। मेरा ईमेल demo@example.invalid है।'),
    ('S2', 'रवि कुमार का पता 12 काल्पनिक मार्ग, डेमो नगर है, पिन ५६०००१।'),
    ('S3', 'Mera naam Sita Rao hai. Email demo@example.invalid par bhejo.'),
    ('S3', 'Ravi Kumar ka aadhaar 0123 4567 8901 hai aur phone 9000000000.'),
    ('S4', 'Hi team, मेरा नाम आशा डेमो है and my email is asha@example.invalid.'),
    ('S4', 'Please call रवि कुमार on ९००००००००० after 5 pm.'),
]


def _env(offline: bool) -> None:
    os.environ['HF_HOME'] = str(HF_HOME)
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    os.environ['DO_NOT_TRACK'] = '1'
    if offline:
        os.environ['HF_HUB_OFFLINE'] = '1'
        os.environ['TRANSFORMERS_OFFLINE'] = '1'


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _memory_mb() -> dict:
    """Current and peak working set of this process (Windows psapi); empty elsewhere."""
    if sys.platform != 'win32':
        return {}

    class PMC(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                    ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
    pmc = PMC(); pmc.cb = ctypes.sizeof(PMC)
    psapi = ctypes.WinDLL('psapi')
    kernel32 = ctypes.WinDLL('kernel32')
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return {'working_set_mb': round(pmc.WorkingSetSize / 2**20, 1),
            'peak_working_set_mb': round(pmc.PeakWorkingSetSize / 2**20, 1)}


def download() -> None:
    _env(offline=False)
    from huggingface_hub import snapshot_download
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    # Only config + safetensors (never the pickle pytorch_model.bin).
    snapshot_download(MODEL_ID, revision=MODEL_REV, local_dir=MODEL_DIR,
                      allow_patterns=['gliner_config.json', 'model.safetensors'])
    tok_dir = ROOT / 'models' / 'mdeberta-v3-base-tokenizer'
    snapshot_download(TOKENIZER_ID, revision=TOKENIZER_REV, local_dir=tok_dir,
                      allow_patterns=['tokenizer_config.json', 'spm.model', 'config.json'])
    # Pinned tokenizer next to the weights so GLiNER loads it from the model dir.
    # config.json (encoder config, model_type deberta-v2) lets AutoTokenizer pick the right
    # class; GLiNER itself reads gliner_config.json.
    for name in ('tokenizer_config.json', 'spm.model', 'config.json'):
        shutil.copy2(tok_dir / name, MODEL_DIR / name)
    # GLiNER builds its encoder from AutoConfig.from_pretrained(<hub name>), so the encoder
    # config.json must be in the project-local HF cache. Fetched via 'main' (the only ref the
    # offline resolver reads) and checked against the pinned revision.
    cached = Path(snapshot_download(TOKENIZER_ID, revision='main', allow_patterns=['config.json']))
    if cached.name != TOKENIZER_REV:
        sys.exit(f'{TOKENIZER_ID} main is now {cached.name}, expected pinned {TOKENIZER_REV}; re-audit')
    digest = _sha256(MODEL_DIR / 'model.safetensors')
    print('model.safetensors sha256 ok' if digest == WEIGHTS_SHA256 else f'SHA256 MISMATCH {digest}')
    if digest != WEIGHTS_SHA256:
        sys.exit(2)


def _block_network() -> None:
    def refuse(*_a, **_k):
        raise RuntimeError('network blocked during offline W04 benchmark')
    socket.socket.connect = refuse  # type: ignore[assignment]
    socket.create_connection = refuse  # type: ignore[assignment]


def bench() -> None:
    _env(offline=True)
    _block_network()
    digest = _sha256(MODEL_DIR / 'model.safetensors')
    if digest != WEIGHTS_SHA256:
        sys.exit(f'weights sha256 mismatch: {digest}')
    mem_start = _memory_mb()
    t0 = time.perf_counter()
    import torch
    from gliner import GLiNER
    import gliner, transformers
    t_import = time.perf_counter() - t0
    torch.set_grad_enabled(False)
    t1 = time.perf_counter()
    model = GLiNER.from_pretrained(str(MODEL_DIR), local_files_only=True, map_location='cpu')
    model.eval()
    t_load = time.perf_counter() - t1
    mem_loaded = _memory_mb()
    labels = list(LABELS)

    first_call = None
    for i in range(WARMUP):
        ts = time.perf_counter()
        model.predict_entities(PROMPTS[0][1], labels, threshold=THRESHOLD)
        if i == 0:
            first_call = time.perf_counter() - ts

    per_prompt, all_ms, offset_errors = [], [], 0
    for slice_id, text in PROMPTS:
        times = []
        for _ in range(ITERATIONS):
            ts = time.perf_counter()
            ents = model.predict_entities(text, labels, threshold=THRESHOLD)
            times.append((time.perf_counter() - ts) * 1000)
        preds = []
        for e in ents:
            ok = text[e['start']:e['end']] == e['text']
            offset_errors += not ok
            preds.append({'label': LABELS.get(e['label']), 'raw_label': e['label'], 'start': e['start'],
                          'end': e['end'], 'text': e['text'], 'score': round(float(e['score']), 3),
                          'offset_matches_text': ok})
        all_ms += times
        per_prompt.append({'slice': slice_id, 'chars': len(text), 'p50_ms': round(statistics.median(times), 1),
                           'max_ms': round(max(times), 1), 'predictions': preds})

    qs = statistics.quantiles(all_ms, n=20)
    result = {
        'run_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'model_id': MODEL_ID, 'model_revision': MODEL_REV, 'weights_sha256_verified': True,
        'tokenizer': f'{TOKENIZER_ID}@{TOKENIZER_REV}',
        'offline': {'HF_HUB_OFFLINE': os.environ['HF_HUB_OFFLINE'], 'sockets_blocked': True},
        'env': {'python': platform.python_version(), 'torch': torch.__version__, 'gliner': gliner.__version__,
                'transformers': transformers.__version__, 'cpu': platform.processor(),
                'torch_threads': torch.get_num_threads(), 'cuda_used': False, 'os': platform.platform()},
        'settings': {'threshold': THRESHOLD, 'batch_size': 1, 'warmup': WARMUP, 'iterations_per_prompt': ITERATIONS,
                     'labels': labels},
        'timing_s': {'import': round(t_import, 2), 'model_load': round(t_load, 2),
                     'first_inference': round(first_call, 3)},
        'latency_ms_warm': {'n': len(all_ms), 'p50': round(statistics.median(all_ms), 1),
                            'p95': round(qs[18], 1), 'mean': round(statistics.fmean(all_ms), 1),
                            'max': round(max(all_ms), 1)},
        'memory_mb': {'start': mem_start, 'after_load': mem_loaded, 'end': _memory_mb()},
        'offset_mismatches': offset_errors,
        'per_prompt': per_prompt,
        'note': 'Fictional demo prompts; NOT an accuracy evaluation.',
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"gliner_cpu_{result['run_utc'].replace(':', '').replace('-', '')}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    summary = {k: result[k] for k in ('timing_s', 'latency_ms_warm', 'memory_mb', 'offset_mismatches')}
    print(json.dumps(summary, indent=1))
    print('raw results:', out.relative_to(ROOT))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['download', 'bench'])
    {'download': download, 'bench': bench}[parser.parse_args().phase]()
